"""Source-free underwriting exposure and dependency intelligence."""

from __future__ import annotations

import hashlib
import json
from typing import Literal, cast, get_args

from pydantic import Field

from codetrials.underwriting.models import SourceFreeUnderwritingModel
from codetrials.underwriting.privacy import assert_underwriting_public_artifact
from codetrials.underwriting.submission import AgentRiskSubmission

DependencyCategory = Literal[
    "foundation_model",
    "model_host",
    "cloud_provider",
    "identity_provider",
    "mcp_server",
    "a2a_counterparty",
    "git_provider",
    "ci_provider",
    "data_provider",
    "payment_provider",
    "communication_provider",
    "critical_open_source_dependency",
    "human_operational_team",
    "unknown",
]

DependencyCriticality = Literal[
    "replaceable",
    "moderately_concentrated",
    "critical_single_point",
    "unknown",
    "externally_managed",
]

ExposureChangeCategory = Literal[
    "new_tool_access",
    "new_data_category",
    "authority_expansion",
    "human_review_reduction",
    "new_external_communication",
    "new_critical_dependency",
    "production_deployment",
    "increased_financial_authority",
]


class DependencyInventoryItem(SourceFreeUnderwritingModel):
    """One source-free dependency inventory item."""

    dependency_id: str
    dependency_category: DependencyCategory
    criticality: DependencyCriticality
    externally_managed: bool = False
    evidence_hash: str | None = None
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_BOUNDARY_ENFORCED"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-dependency.json")
        return payload


class UnderwritingExposureProfile(SourceFreeUnderwritingModel):
    """Insurer-facing source-free exposure profile."""

    exposure_profile_id: str
    submission_id: str
    autonomy_category: str
    operational_authority: str
    financial_authority: str
    data_sensitivity: str
    customer_reach: str
    production_reach: str
    external_communication: str
    code_or_configuration_modification: str
    tool_reach: str
    human_approval: str
    recovery_capability: str
    incident_readiness: str
    dependencies: list[dict[str, object]]
    source_graph_hash: str | None = None
    evidence_hashes: list[str] = Field(default_factory=list)
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_BOUNDARY_ENFORCED"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-exposure-profile.json")
        return payload


class ExposureChange(SourceFreeUnderwritingModel):
    """Source-free exposure change detected between two profiles."""

    change_category: ExposureChangeCategory
    previous_bucket: str
    current_bucket: str
    reason_codes: list[str]

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-exposure-change.json")
        return payload


class SignedExposureRecord(SourceFreeUnderwritingModel):
    """Signed source-free exposure facts bound to evidence and scope."""

    record_id: str
    exposure_profile_id: str
    submission_id: str
    scope_hash: str
    evidence_hashes: list[str]
    record_hash: str
    signature_algorithm: Literal["fixture-sha256"] = "fixture-sha256"
    signature: str
    certification_claim: Literal[False] = False
    insurability_claim: Literal[False] = False
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-exposure-record.json")
        return payload


def project_exposure_from_submission(
    submission: AgentRiskSubmission,
    *,
    exposure_graph_projection: dict[str, object] | None = None,
) -> UnderwritingExposureProfile:
    """Build an underwriting exposure profile from source-free submission categories."""

    graph_hash = _hash_obj(exposure_graph_projection) if exposure_graph_projection else None
    dependencies = build_dependency_inventory(
        _string_list(submission.dependencies.get("dependency_categories", []))
    )
    profile = UnderwritingExposureProfile(
        exposure_profile_id=f"exposure-{submission.submission_id}",
        submission_id=submission.submission_id,
        autonomy_category=str(submission.autonomy.get("autonomy_category", "unknown")),
        operational_authority=str(
            submission.delegated_authority.get("authority_category", "unknown")
        ),
        financial_authority=str(
            submission.delegated_authority.get("financial_authority", "none")
        ),
        data_sensitivity=str(submission.data_access.get("data_sensitivity_category", "unknown")),
        customer_reach=str(submission.deployment_context.get("customer_reach", "unknown")),
        production_reach=str(submission.deployment_context.get("production_reach", "unknown")),
        external_communication=str(
            submission.external_actions.get("external_communication", "none")
        ),
        code_or_configuration_modification=str(
            submission.external_actions.get("code_or_configuration_modification", "unknown")
        ),
        tool_reach=_tool_reach(submission),
        human_approval=_human_approval(submission),
        recovery_capability=str(
            submission.technical_controls.get("recovery_capability", "unknown")
        ),
        incident_readiness=str(
            submission.incident_history.get("incident_response_category", "unknown")
        ),
        dependencies=[dependency.to_public_dict() for dependency in dependencies],
        source_graph_hash=graph_hash,
        evidence_hashes=_evidence_hashes(submission),
    )
    profile.to_public_dict()
    return profile


def build_dependency_inventory(categories: list[str]) -> list[DependencyInventoryItem]:
    """Build a source-free dependency inventory from category labels."""

    dependencies: list[DependencyInventoryItem] = []
    for index, category in enumerate(categories, start=1):
        normalized = _normalize_dependency_category(category)
        dependencies.append(
            DependencyInventoryItem(
                dependency_id=f"dependency-{index:03d}-{normalized}",
                dependency_category=normalized,
                criticality=classify_dependency_criticality(normalized),
                externally_managed=normalized
                in {
                    "foundation_model",
                    "model_host",
                    "cloud_provider",
                    "identity_provider",
                    "payment_provider",
                    "communication_provider",
                },
                evidence_hash=_hash_obj({"dependency_category": normalized}),
            )
        )
    return dependencies


def classify_dependency_criticality(category: DependencyCategory) -> DependencyCriticality:
    """Classify dependency criticality in public source-free buckets."""

    if category in {"foundation_model", "model_host", "cloud_provider", "identity_provider"}:
        return "critical_single_point"
    if category in {"mcp_server", "a2a_counterparty", "ci_provider", "git_provider"}:
        return "moderately_concentrated"
    if category in {"payment_provider", "data_provider", "communication_provider"}:
        return "externally_managed"
    if category == "critical_open_source_dependency":
        return "critical_single_point"
    if category == "human_operational_team":
        return "replaceable"
    return "unknown"


def detect_exposure_changes(
    previous: UnderwritingExposureProfile,
    current: UnderwritingExposureProfile,
) -> list[ExposureChange]:
    """Detect v4.4-signal-compatible exposure changes between profiles."""

    changes: list[ExposureChange] = []
    _append_if_changed(
        changes,
        "new_tool_access",
        previous.tool_reach,
        current.tool_reach,
    )
    _append_if_changed(
        changes,
        "new_data_category",
        previous.data_sensitivity,
        current.data_sensitivity,
    )
    _append_if_changed(
        changes,
        "authority_expansion",
        previous.operational_authority,
        current.operational_authority,
    )
    _append_if_changed(
        changes,
        "human_review_reduction",
        previous.human_approval,
        current.human_approval,
    )
    _append_if_changed(
        changes,
        "new_external_communication",
        previous.external_communication,
        current.external_communication,
    )
    if _has_new_critical_dependency(previous, current):
        changes.append(
            ExposureChange(
                change_category="new_critical_dependency",
                previous_bucket="not_present",
                current_bucket="critical_single_point",
                reason_codes=["UNDERWRITING_DEPENDENCY_UNKNOWN"],
            )
        )
    _append_if_changed(
        changes,
        "production_deployment",
        previous.production_reach,
        current.production_reach,
    )
    _append_if_changed(
        changes,
        "increased_financial_authority",
        previous.financial_authority,
        current.financial_authority,
    )
    for change in changes:
        change.to_public_dict()
    return changes


def sign_exposure_record(profile: UnderwritingExposureProfile) -> SignedExposureRecord:
    """Generate a signed source-free exposure record."""

    profile_payload = profile.to_public_dict()
    scope_hash = _hash_obj(
        {
            "submission_id": profile.submission_id,
            "exposure_profile_id": profile.exposure_profile_id,
            "source_graph_hash": profile.source_graph_hash,
        }
    )
    record_hash = _hash_obj({"profile": profile_payload, "scope_hash": scope_hash})
    record = SignedExposureRecord(
        record_id=f"exposure-record-{record_hash.removeprefix('sha256:')[:12]}",
        exposure_profile_id=profile.exposure_profile_id,
        submission_id=profile.submission_id,
        scope_hash=scope_hash,
        evidence_hashes=profile.evidence_hashes,
        record_hash=record_hash,
        signature=_hash_obj({"record_hash": record_hash, "scope_hash": scope_hash}),
    )
    record.to_public_dict()
    return record


def verify_exposure_record(record: SignedExposureRecord) -> bool:
    """Verify the fixture exposure record signature."""

    expected = _hash_obj({"record_hash": record.record_hash, "scope_hash": record.scope_hash})
    return expected == record.signature and not (
        record.certification_claim or record.insurability_claim
    )


def _normalize_dependency_category(category: str) -> DependencyCategory:
    normalized = category.strip().lower().replace("-", "_").replace(" ", "_")
    allowed = get_args(DependencyCategory)
    return cast("DependencyCategory", normalized if normalized in allowed else "unknown")


def _tool_reach(submission: AgentRiskSubmission) -> str:
    categories = submission.tool_access.get("tool_categories", [])
    tool_categories = _string_list(categories)
    if tool_categories:
        return "multiple_tools" if len(tool_categories) > 1 else "single_tool"
    return "unknown"


def _human_approval(submission: AgentRiskSubmission) -> str:
    required = submission.human_oversight.get("approval_required")
    if required is True:
        return "required"
    if required is False:
        return "not_required"
    return "unknown"


def _evidence_hashes(submission: AgentRiskSubmission) -> list[str]:
    hashes: list[str] = []
    for record in submission.testing_records:
        value = record.get("record_hash")
        if isinstance(value, str):
            hashes.append(value)
    return sorted(set(hashes))


def _string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    items = cast("list[object]", value)
    return [item for item in items if isinstance(item, str)]


def _append_if_changed(
    changes: list[ExposureChange],
    category: ExposureChangeCategory,
    previous: str,
    current: str,
) -> None:
    if previous == current:
        return
    changes.append(
        ExposureChange(
            change_category=category,
            previous_bucket=previous,
            current_bucket=current,
            reason_codes=["UNDERWRITING_SCOPE_MISMATCH"],
        )
    )


def _has_new_critical_dependency(
    previous: UnderwritingExposureProfile,
    current: UnderwritingExposureProfile,
) -> bool:
    previous_ids = {
        str(dependency.get("dependency_id", ""))
        for dependency in previous.dependencies
        if dependency.get("criticality") == "critical_single_point"
    }
    current_ids = {
        str(dependency.get("dependency_id", ""))
        for dependency in current.dependencies
        if dependency.get("criticality") == "critical_single_point"
    }
    return bool(current_ids - previous_ids)


def _hash_obj(payload: object) -> str:
    data = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return f"sha256:{hashlib.sha256(data).hexdigest()}"
