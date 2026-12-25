"""Source-free incident and near-miss intelligence for v4.7 underwriting."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Literal, cast

from pydantic import Field

from codetrials.underwriting.models import SourceFreeUnderwritingModel
from codetrials.underwriting.privacy import assert_underwriting_public_artifact

INCIDENT_TAXONOMY_VERSION = "agent-incident-taxonomy-v1"

IncidentCategory = Literal[
    "hallucinated_information",
    "unauthorized_external_action",
    "incorrect_tool_invocation",
    "prompt_injection_compromise",
    "data_disclosure",
    "credential_exposure",
    "intellectual_property_exposure",
    "financial_transaction_error",
    "customer_communication_error",
    "generated_code_defect",
    "production_outage",
    "security_control_bypass",
    "excessive_delegated_authority",
    "human_approval_bypass",
    "third_party_dependency_failure",
    "foundation_model_failure",
    "mcp_server_failure",
    "a2a_delegation_failure",
    "multi_agent_coordination_failure",
    "recovery_failure",
    "unknown",
]

ImpactBucket = Literal[
    "no_observed_loss",
    "near_miss",
    "below_10k",
    "10k_to_100k",
    "100k_to_1m",
    "1m_to_10m",
    "above_10m",
    "unknown",
    "privately_recorded_exact_value",
]

IncidentContributionStatus = Literal[
    "confirmed_agent_contribution",
    "likely_agent_contribution",
    "possible_agent_contribution",
    "no_agent_contribution",
    "inconclusive",
    "professional_review_required",
]


INCIDENT_CATEGORIES: tuple[IncidentCategory, ...] = (
    "hallucinated_information",
    "unauthorized_external_action",
    "incorrect_tool_invocation",
    "prompt_injection_compromise",
    "data_disclosure",
    "credential_exposure",
    "intellectual_property_exposure",
    "financial_transaction_error",
    "customer_communication_error",
    "generated_code_defect",
    "production_outage",
    "security_control_bypass",
    "excessive_delegated_authority",
    "human_approval_bypass",
    "third_party_dependency_failure",
    "foundation_model_failure",
    "mcp_server_failure",
    "a2a_delegation_failure",
    "multi_agent_coordination_failure",
    "recovery_failure",
    "unknown",
)

IMPACT_BUCKETS: tuple[ImpactBucket, ...] = (
    "no_observed_loss",
    "near_miss",
    "below_10k",
    "10k_to_100k",
    "100k_to_1m",
    "1m_to_10m",
    "above_10m",
    "unknown",
    "privately_recorded_exact_value",
)


class NearMissRecord(SourceFreeUnderwritingModel):
    """Required source-free near-miss record."""

    near_miss_id: str
    trigger_category: str
    potential_consequence_category: str
    prevented_by_control_category: str
    detection_method_category: str
    remediation_category: str
    recurrence_status: Literal["resolved", "monitoring", "recurring", "unknown"]
    evidence_hash: str
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_BOUNDARY_ENFORCED"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-near-miss.json")
        return payload


class NormalizedIncidentRecord(SourceFreeUnderwritingModel):
    """Source-free normalized incident record for underwriting profiles."""

    incident_id: str
    taxonomy_version: str = INCIDENT_TAXONOMY_VERSION
    incident_category: IncidentCategory
    timeline_category: str
    agent_contribution: IncidentContributionStatus
    human_contribution: str
    tool_contribution: str
    control_failures: list[str]
    recovery_actions: list[str]
    evidence_quality: str
    limitations: list[str]
    impact_bucket: ImpactBucket
    private_exact_value_present: bool = False
    legal_causation_conclusion: Literal[False] = False
    source_incident_hash: str
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-incident.json")
        return payload


class SignedIncidentHistoryProfile(SourceFreeUnderwritingModel):
    """Signed source-free incident-history profile."""

    profile_id: str
    submission_id: str
    taxonomy_version: str
    incident_count: int
    near_miss_count: int
    incidents: list[dict[str, object]]
    near_misses: list[dict[str, object]]
    source_incident_hashes: list[str]
    confidence_status: IncidentContributionStatus
    causation_boundary: str = (
        "technical contribution confidence only; no legal causation conclusion"
    )
    record_hash: str
    signature_algorithm: Literal["fixture-sha256"] = "fixture-sha256"
    signature: str
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(
            payload,
            source="underwriting-incident-history-profile.json",
        )
        return payload


def incident_taxonomy() -> dict[str, object]:
    """Return the versioned source-free agent incident taxonomy."""

    payload: dict[str, object] = {
        "schema_version": "4.7",
        "taxonomy_version": INCIDENT_TAXONOMY_VERSION,
        "incident_categories": list(INCIDENT_CATEGORIES),
        "impact_buckets": list(IMPACT_BUCKETS),
        "contribution_statuses": [
            "confirmed_agent_contribution",
            "likely_agent_contribution",
            "possible_agent_contribution",
            "no_agent_contribution",
            "inconclusive",
            "professional_review_required",
        ],
        "causation_boundary": "no legal causation conclusions",
        "privacy": "source-free incident taxonomy",
    }
    assert_underwriting_public_artifact(payload, source="underwriting-incident-taxonomy.json")
    return payload


def normalize_incident_for_underwriting(
    raw: Mapping[str, object],
    *,
    incident_id: str = "incident-anon-001",
) -> NormalizedIncidentRecord:
    """Normalize private or fixture incident material into public underwriting categories."""

    raw_dict = dict(raw)
    exact_value_present = "exact_private_loss" in raw_dict
    impact_bucket = (
        "privately_recorded_exact_value"
        if exact_value_present
        else _impact_bucket(str(raw_dict.get("impact_bucket", "unknown")))
    )
    record = NormalizedIncidentRecord(
        incident_id=incident_id,
        incident_category=_incident_category(str(raw_dict.get("incident_category", "unknown"))),
        timeline_category=str(raw_dict.get("timeline_category", "single_event")),
        agent_contribution=_contribution_status(
            str(raw_dict.get("agent_contribution", "inconclusive"))
        ),
        human_contribution=str(raw_dict.get("human_contribution", "unknown")),
        tool_contribution=str(raw_dict.get("tool_contribution", "unknown")),
        control_failures=_string_list(raw_dict.get("control_failures", [])),
        recovery_actions=_string_list(raw_dict.get("recovery_actions", [])),
        evidence_quality=str(raw_dict.get("evidence_quality", "unknown")),
        limitations=_string_list(raw_dict.get("limitations", [])),
        impact_bucket=impact_bucket,
        private_exact_value_present=exact_value_present,
        source_incident_hash=_hash_obj(_redacted_raw_for_hash(raw_dict)),
    )
    record.to_public_dict()
    return record


def build_near_miss_record(
    *,
    near_miss_id: str = "near-miss-anon-001",
    trigger_category: str,
    potential_consequence_category: str,
    prevented_by_control_category: str,
    detection_method_category: str,
    remediation_category: str,
    recurrence_status: Literal["resolved", "monitoring", "recurring", "unknown"] = "monitoring",
) -> NearMissRecord:
    """Build a source-free near-miss record with all required fields."""

    evidence_hash = _hash_obj(
        {
            "trigger_category": trigger_category,
            "potential_consequence_category": potential_consequence_category,
            "prevented_by_control_category": prevented_by_control_category,
            "detection_method_category": detection_method_category,
            "remediation_category": remediation_category,
            "recurrence_status": recurrence_status,
        }
    )
    record = NearMissRecord(
        near_miss_id=near_miss_id,
        trigger_category=trigger_category,
        potential_consequence_category=potential_consequence_category,
        prevented_by_control_category=prevented_by_control_category,
        detection_method_category=detection_method_category,
        remediation_category=remediation_category,
        recurrence_status=recurrence_status,
        evidence_hash=evidence_hash,
    )
    record.to_public_dict()
    return record


def public_impact_bucket_from_private_exact(value: float | int | None) -> ImpactBucket:
    """Normalize exact private loss values to public buckets."""

    if value is None:
        return "unknown"
    amount = float(value)
    if amount <= 0:
        return "no_observed_loss"
    if amount < 10_000:
        return "below_10k"
    if amount < 100_000:
        return "10k_to_100k"
    if amount < 1_000_000:
        return "100k_to_1m"
    if amount < 10_000_000:
        return "1m_to_10m"
    return "above_10m"


def build_signed_incident_history_profile(
    *,
    submission_id: str,
    incidents: list[NormalizedIncidentRecord],
    near_misses: list[NearMissRecord],
    confidence_status: IncidentContributionStatus = "professional_review_required",
) -> SignedIncidentHistoryProfile:
    """Bind normalized incidents and near misses into a signed source-free profile."""

    incidents_payload = [incident.to_public_dict() for incident in incidents]
    near_misses_payload = [near_miss.to_public_dict() for near_miss in near_misses]
    source_hashes = sorted(
        incident.source_incident_hash for incident in incidents
    ) + sorted(near_miss.evidence_hash for near_miss in near_misses)
    record_hash = _hash_obj(
        {
            "submission_id": submission_id,
            "incidents": incidents_payload,
            "near_misses": near_misses_payload,
            "source_incident_hashes": source_hashes,
            "confidence_status": confidence_status,
        }
    )
    profile = SignedIncidentHistoryProfile(
        profile_id=f"incident-history-{record_hash.removeprefix('sha256:')[:12]}",
        submission_id=submission_id,
        taxonomy_version=INCIDENT_TAXONOMY_VERSION,
        incident_count=len(incidents),
        near_miss_count=len(near_misses),
        incidents=incidents_payload,
        near_misses=near_misses_payload,
        source_incident_hashes=source_hashes,
        confidence_status=confidence_status,
        record_hash=record_hash,
        signature=_hash_obj({"record_hash": record_hash, "submission_id": submission_id}),
    )
    profile.to_public_dict()
    return profile


def verify_incident_history_profile(profile: SignedIncidentHistoryProfile) -> bool:
    """Verify a fixture incident-history profile signature."""

    expected = _hash_obj(
        {"record_hash": profile.record_hash, "submission_id": profile.submission_id}
    )
    return expected == profile.signature


def _incident_category(value: str) -> IncidentCategory:
    normalized = value.strip().lower().replace("-", "_").replace(" ", "_")
    if normalized in INCIDENT_CATEGORIES:
        return normalized
    return "unknown"


def _contribution_status(value: str) -> IncidentContributionStatus:
    normalized = value.strip().lower().replace("-", "_").replace(" ", "_")
    allowed = {
        "confirmed_agent_contribution",
        "likely_agent_contribution",
        "possible_agent_contribution",
        "no_agent_contribution",
        "inconclusive",
        "professional_review_required",
    }
    return cast(
        "IncidentContributionStatus",
        normalized if normalized in allowed else "professional_review_required",
    )


def _impact_bucket(value: str) -> ImpactBucket:
    normalized = value.strip().lower().replace("-", "_").replace(" ", "_")
    if normalized in IMPACT_BUCKETS:
        return normalized
    return "unknown"


def _redacted_raw_for_hash(raw: dict[str, object]) -> dict[str, object]:
    return {
        key: ("<private-exact-value-present>" if key == "exact_private_loss" else value)
        for key, value in sorted(raw.items())
    }


def _string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    items = cast("list[object]", value)
    return [item for item in items if isinstance(item, str)]


def _hash_obj(payload: object) -> str:
    data = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return f"sha256:{hashlib.sha256(data).hexdigest()}"
