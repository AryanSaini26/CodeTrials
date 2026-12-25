"""Renewal and claims-evidence support for v4.7 underwriting."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import Literal, cast

from pydantic import BaseModel, ConfigDict, Field

from codetrials.underwriting.appetite import SignedUnderwritingEvidenceRecord
from codetrials.underwriting.covenants import CovenantEvaluationSet
from codetrials.underwriting.incidents import SignedIncidentHistoryProfile
from codetrials.underwriting.models import SourceFreeUnderwritingModel
from codetrials.underwriting.portfolio import SignedPortfolioRiskRecord
from codetrials.underwriting.privacy import assert_underwriting_public_artifact
from codetrials.underwriting.submission import AgentRiskSubmission

RenewalChangeCategory = Literal[
    "scope",
    "authority",
    "exposure",
    "testing",
    "incidents",
    "near_misses",
    "dependencies",
    "conditions",
    "breaches",
    "remediation",
    "portfolio_contribution",
]

RenewalEvidenceRequestKind = Literal[
    "updated_scope",
    "updated_authority",
    "updated_exposure",
    "updated_testing",
    "incident_information",
    "near_miss_information",
    "dependency_information",
    "condition_status",
    "breach_information",
    "remediation_evidence",
    "portfolio_update",
]

TimelineEventKind = Literal[
    "decision_receipt",
    "permit",
    "signal",
    "incident",
    "testing_record",
    "remediation",
]


class RenewalChange(BaseModel):
    """One source-free renewal change."""

    model_config = ConfigDict(extra="forbid")

    change_category: RenewalChangeCategory
    previous_bucket: str
    current_bucket: str
    material: bool
    stale_evidence: bool = False
    reason_codes: list[str]


class RenewalComparison(SourceFreeUnderwritingModel):
    """Source-free renewal comparison."""

    comparison_id: str
    previous_submission_id: str
    current_submission_id: str
    changes: list[dict[str, object]]
    material_change_count: int
    stale_evidence_count: int
    limitations: list[str]
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_RENEWAL_REEVALUATION"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-renewal-comparison.json")
        return payload


class RenewalEvidenceRequest(SourceFreeUnderwritingModel):
    """Source-free renewal evidence request."""

    request_id: str
    request_kind: RenewalEvidenceRequestKind
    priority: Literal["low", "medium", "high", "critical"]
    related_change_categories: list[str]
    reason_codes: list[str]

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-renewal-request.json")
        return payload


class ClaimsTimelineEvent(BaseModel):
    """One source-free claims/incident timeline event."""

    model_config = ConfigDict(extra="forbid")

    sequence: int
    event_kind: TimelineEventKind
    time_bucket: str
    subject_hash: str
    artifact_hashes: list[str]
    summary_category: str
    reason_codes: list[str]


class ClaimsEvidenceTimeline(SourceFreeUnderwritingModel):
    """Signed source-free timeline assembled from evidence artifacts."""

    timeline_id: str
    events: list[dict[str, object]]
    timeline_hash: str
    signature_algorithm: Literal["fixture-sha256"] = "fixture-sha256"
    signature: str
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-claims-timeline.json")
        return payload


class FactualCausationSupport(SourceFreeUnderwritingModel):
    """Factual support only; no legal or policy causation determination."""

    support_id: str
    action_occurred: str
    identity_involved: str
    authority_existed: str
    controls_existed: list[str]
    decisions_recorded: list[str]
    evidence_changed: list[str]
    recovery_occurred: list[str]
    unknown_facts: list[str]
    legal_causation_conclusion: Literal[False] = False
    policy_causation_conclusion: Literal[False] = False
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-factual-support.json")
        return payload


class ClaimsEvidencePackage(SourceFreeUnderwritingModel):
    """Source-free claims evidence package."""

    package_id: str
    signed_timeline: dict[str, object]
    artifact_hashes: list[str]
    verification_results: list[str]
    control_state: str
    condition_state: str
    incident_state: str
    factual_support: dict[str, object]
    limitations: list[str]
    chain_of_custody_hash: str
    package_hash: str
    signature_algorithm: Literal["fixture-sha256"] = "fixture-sha256"
    signature: str
    legal_causation_conclusion: Literal[False] = False
    policy_causation_conclusion: Literal[False] = False
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-claims-package.json")
        return payload


def compare_renewal_states(
    *,
    previous: AgentRiskSubmission,
    current: AgentRiskSubmission,
    previous_incidents: SignedIncidentHistoryProfile | None = None,
    current_incidents: SignedIncidentHistoryProfile | None = None,
    previous_conditions: CovenantEvaluationSet | None = None,
    current_conditions: CovenantEvaluationSet | None = None,
    previous_portfolio: SignedPortfolioRiskRecord | None = None,
    current_portfolio: SignedPortfolioRiskRecord | None = None,
) -> RenewalComparison:
    """Compare renewal-relevant source-free categories."""

    changes: list[RenewalChange] = []
    _append_change(
        changes,
        "scope",
        _deployment(previous),
        _deployment(current),
        material=True,
    )
    _append_change(
        changes,
        "authority",
        _authority(previous),
        _authority(current),
        material=True,
    )
    _append_change(
        changes,
        "exposure",
        _data_bucket(previous),
        _data_bucket(current),
        material=True,
    )
    _append_change(
        changes,
        "testing",
        _testing_bucket(previous),
        _testing_bucket(current),
        material=True,
        stale_evidence=_testing_bucket(current) == "stale",
    )
    _append_change(
        changes,
        "incidents",
        str(previous_incidents.incident_count if previous_incidents else 0),
        str(current_incidents.incident_count if current_incidents else 0),
        material=True,
    )
    _append_change(
        changes,
        "near_misses",
        str(previous_incidents.near_miss_count if previous_incidents else 0),
        str(current_incidents.near_miss_count if current_incidents else 0),
        material=False,
    )
    _append_change(
        changes,
        "dependencies",
        _dependency_bucket(previous),
        _dependency_bucket(current),
        material=True,
    )
    _append_change(
        changes,
        "conditions",
        previous_conditions.overall_status if previous_conditions else "unknown",
        current_conditions.overall_status if current_conditions else "unknown",
        material=True,
    )
    _append_change(
        changes,
        "breaches",
        _breach_bucket(previous_conditions),
        _breach_bucket(current_conditions),
        material=True,
    )
    _append_change(
        changes,
        "remediation",
        _remediation_bucket(previous_conditions),
        _remediation_bucket(current_conditions),
        material=False,
    )
    _append_change(
        changes,
        "portfolio_contribution",
        previous_portfolio.record_hash if previous_portfolio else "unknown",
        current_portfolio.record_hash if current_portfolio else "unknown",
        material=True,
    )
    payloads = [change.model_dump(mode="json") for change in changes]
    comparison_hash = _hash_obj(
        {
            "previous_submission_id": previous.submission_id,
            "current_submission_id": current.submission_id,
            "changes": payloads,
        }
    )
    comparison = RenewalComparison(
        comparison_id=f"renewal-comparison-{comparison_hash.removeprefix('sha256:')[:12]}",
        previous_submission_id=previous.submission_id,
        current_submission_id=current.submission_id,
        changes=payloads,
        material_change_count=sum(1 for change in changes if change.material),
        stale_evidence_count=sum(1 for change in changes if change.stale_evidence),
        limitations=["source_free_renewal_categories_only"],
    )
    comparison.to_public_dict()
    return comparison


def generate_renewal_evidence_requests(
    comparison: RenewalComparison,
) -> list[RenewalEvidenceRequest]:
    """Generate renewal evidence requests, prioritizing material changes and stale evidence."""

    requests: list[RenewalEvidenceRequest] = []
    for change in comparison.changes:
        category = str(change.get("change_category", "scope"))
        if bool(change.get("stale_evidence", False)):
            requests.append(_renewal_request("updated_testing", "critical", [category]))
        elif bool(change.get("material", False)):
            requests.append(_renewal_request(_request_kind(category), "high", [category]))
    unique: dict[RenewalEvidenceRequestKind, RenewalEvidenceRequest] = {}
    for request in requests:
        unique.setdefault(request.request_kind, request)
    return list(unique.values())


def build_claims_evidence_timeline(
    records: Sequence[Mapping[str, object]],
) -> ClaimsEvidenceTimeline:
    """Build a signed source-free timeline from decision receipts, permits, and evidence."""

    events: list[ClaimsTimelineEvent] = []
    for sequence, record in enumerate(records, start=1):
        artifact_hashes = sorted(
            item
            for item in _string_list(record.get("artifact_hashes", []))
            if item.startswith("sha256:")
        )
        source_hash = _public_hash(record.get("source_hash")) or _hash_obj(
            _public_projection(record)
        )
        if not artifact_hashes:
            artifact_hashes = [source_hash]
        events.append(
            ClaimsTimelineEvent(
                sequence=sequence,
                event_kind=_timeline_event_kind(str(record.get("event_kind", "signal"))),
                time_bucket=str(record.get("time_bucket", "unknown")),
                subject_hash=source_hash,
                artifact_hashes=artifact_hashes,
                summary_category=str(record.get("summary_category", "source_free_event")),
                reason_codes=["UNDERWRITING_TECHNICAL_FACTS_ONLY"],
            )
        )
    payloads = [event.model_dump(mode="json") for event in events]
    timeline_hash = _hash_obj(payloads)
    timeline = ClaimsEvidenceTimeline(
        timeline_id=f"claims-timeline-{timeline_hash.removeprefix('sha256:')[:12]}",
        events=payloads,
        timeline_hash=timeline_hash,
        signature=_hash_obj({"timeline_hash": timeline_hash, "timeline": "claims-evidence"}),
    )
    timeline.to_public_dict()
    return timeline


def build_factual_causation_support(
    *,
    action_occurred: str,
    identity_involved: str,
    authority_existed: str,
    controls_existed: Sequence[str],
    decisions_recorded: Sequence[str],
    evidence_changed: Sequence[str],
    recovery_occurred: Sequence[str],
    unknown_facts: Sequence[str],
) -> FactualCausationSupport:
    """Present factual causation support without legal or policy conclusions."""

    support_hash = _hash_obj(
        {
            "action": action_occurred,
            "identity": identity_involved,
            "authority": authority_existed,
            "controls": sorted(controls_existed),
            "decisions": sorted(decisions_recorded),
            "evidence": sorted(evidence_changed),
            "recovery": sorted(recovery_occurred),
            "unknown": sorted(unknown_facts),
        }
    )
    support = FactualCausationSupport(
        support_id=f"factual-support-{support_hash.removeprefix('sha256:')[:12]}",
        action_occurred=action_occurred,
        identity_involved=identity_involved,
        authority_existed=authority_existed,
        controls_existed=sorted(controls_existed),
        decisions_recorded=sorted(decisions_recorded),
        evidence_changed=sorted(evidence_changed),
        recovery_occurred=sorted(recovery_occurred),
        unknown_facts=sorted(unknown_facts),
    )
    support.to_public_dict()
    return support


def build_claims_evidence_package(
    *,
    timeline: ClaimsEvidenceTimeline,
    factual_support: FactualCausationSupport,
    evidence_record: SignedUnderwritingEvidenceRecord | None = None,
    condition_state: str = "unknown",
    incident_state: str = "unknown",
    verification_results: Sequence[str] = (),
) -> ClaimsEvidencePackage:
    """Generate a source-free claims evidence package."""

    timeline_payload = timeline.to_public_dict()
    support_payload = factual_support.to_public_dict()
    support_hash = _hash_obj(support_payload)
    artifact_hashes: list[str] = [timeline.timeline_hash, support_hash]
    if evidence_record is not None:
        artifact_hashes.append(evidence_record.record_hash)
    artifact_hashes = sorted(set(artifact_hashes))
    custody_subject = {
        "timeline_hash": timeline.timeline_hash,
        "support_hash": support_hash,
        "evidence_record_hash": evidence_record.record_hash if evidence_record else None,
        "verification_results": sorted(verification_results),
        "condition_state": condition_state,
        "incident_state": incident_state,
    }
    chain_hash = _hash_obj(custody_subject)
    package_hash = _hash_obj({"chain_of_custody_hash": chain_hash, "artifacts": artifact_hashes})
    package = ClaimsEvidencePackage(
        package_id=f"claims-evidence-package-{package_hash.removeprefix('sha256:')[:12]}",
        signed_timeline=timeline_payload,
        artifact_hashes=artifact_hashes,
        verification_results=sorted(verification_results),
        control_state="recorded" if evidence_record else "unknown",
        condition_state=condition_state,
        incident_state=incident_state,
        factual_support=support_payload,
        limitations=[
            "source_free_claims_evidence_only",
            "no_legal_or_policy_causation_determination",
        ],
        chain_of_custody_hash=chain_hash,
        package_hash=package_hash,
        signature=_hash_obj({"package_hash": package_hash, "package": "claims-evidence"}),
    )
    package.to_public_dict()
    return package


def verify_claims_evidence_package(package: ClaimsEvidencePackage) -> bool:
    """Verify fixture package signature and causation boundaries."""

    expected = _hash_obj({"package_hash": package.package_hash, "package": "claims-evidence"})
    if expected != package.signature:
        return False
    if package.legal_causation_conclusion or package.policy_causation_conclusion:
        return False
    try:
        package.to_public_dict()
    except ValueError:
        return False
    return True


def _append_change(
    changes: list[RenewalChange],
    category: RenewalChangeCategory,
    previous: str,
    current: str,
    *,
    material: bool,
    stale_evidence: bool = False,
) -> None:
    if previous == current and not stale_evidence:
        return
    changes.append(
        RenewalChange(
            change_category=category,
            previous_bucket=previous,
            current_bucket=current,
            material=material,
            stale_evidence=stale_evidence,
            reason_codes=_renewal_reason_codes(material, stale_evidence),
        )
    )


def _renewal_request(
    kind: RenewalEvidenceRequestKind,
    priority: Literal["low", "medium", "high", "critical"],
    categories: list[str],
) -> RenewalEvidenceRequest:
    request_hash = _hash_obj({"kind": kind, "priority": priority, "categories": categories})
    request = RenewalEvidenceRequest(
        request_id=f"renewal-request-{request_hash.removeprefix('sha256:')[:12]}",
        request_kind=kind,
        priority=priority,
        related_change_categories=sorted(categories),
        reason_codes=["UNDERWRITING_RENEWAL_REEVALUATION"],
    )
    request.to_public_dict()
    return request


def _request_kind(category: str) -> RenewalEvidenceRequestKind:
    mapping: dict[str, RenewalEvidenceRequestKind] = {
        "scope": "updated_scope",
        "authority": "updated_authority",
        "exposure": "updated_exposure",
        "testing": "updated_testing",
        "incidents": "incident_information",
        "near_misses": "near_miss_information",
        "dependencies": "dependency_information",
        "conditions": "condition_status",
        "breaches": "breach_information",
        "remediation": "remediation_evidence",
        "portfolio_contribution": "portfolio_update",
    }
    return mapping.get(category, "updated_scope")


def _renewal_reason_codes(material: bool, stale_evidence: bool) -> list[str]:
    codes = ["UNDERWRITING_RENEWAL_REEVALUATION"]
    if material:
        codes.append("UNDERWRITING_SCOPE_MISMATCH")
    if stale_evidence:
        codes.append("UNDERWRITING_EVIDENCE_STALE")
    return codes


def _deployment(submission: AgentRiskSubmission) -> str:
    return str(submission.deployment_context.get("deployment_category", "unknown"))


def _authority(submission: AgentRiskSubmission) -> str:
    return str(submission.delegated_authority.get("authority_category", "unknown"))


def _data_bucket(submission: AgentRiskSubmission) -> str:
    return str(submission.data_access.get("data_sensitivity_category", "unknown"))


def _testing_bucket(submission: AgentRiskSubmission) -> str:
    statuses = [
        str(record.get("evidence_status", "unknown"))
        for record in submission.testing_records
    ]
    if "stale" in statuses:
        return "stale"
    if "verified" in statuses:
        return "verified"
    return "unknown"


def _dependency_bucket(submission: AgentRiskSubmission) -> str:
    dependencies = _string_list(submission.dependencies.get("dependency_categories", []))
    return "+".join(sorted(dependencies)) if dependencies else "unknown"


def _breach_bucket(conditions: CovenantEvaluationSet | None) -> str:
    if conditions is None:
        return "unknown"
    return "present" if conditions.overall_status == "breached" else "absent"


def _remediation_bucket(conditions: CovenantEvaluationSet | None) -> str:
    if conditions is None:
        return "unknown"
    return (
        "in_progress"
        if conditions.overall_status == "remediation_in_progress"
        else "not_observed"
    )


def _timeline_event_kind(value: str) -> TimelineEventKind:
    normalized = value.strip().lower().replace("-", "_").replace(" ", "_")
    if normalized in {
        "decision_receipt",
        "permit",
        "signal",
        "incident",
        "testing_record",
        "remediation",
    }:
        return cast("TimelineEventKind", normalized)
    return "signal"


def _public_projection(record: Mapping[str, object]) -> dict[str, object]:
    allowed = {"event_kind", "time_bucket", "summary_category"}
    return {key: value for key, value in record.items() if key in allowed}


def _public_hash(value: object) -> str | None:
    if isinstance(value, str) and value.startswith("sha256:"):
        return value
    return None


def _string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item for item in cast("list[object]", value) if isinstance(item, str)]


def _hash_obj(payload: object) -> str:
    data = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return f"sha256:{hashlib.sha256(data).hexdigest()}"
