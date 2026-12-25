"""Capability-to-control applicability for AuditOps."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from codetrials.auditops.capabilities.model import CapabilityScope, assess_scope
from codetrials.auditops.frameworks.registry import AuditOpsControl, public_readiness_profile
from codetrials.auditops.models import SourceFreeAuditOpsModel
from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.exchange.common import hash_obj

ApplicabilityStatus = Literal[
    "applicable",
    "conditionally_applicable",
    "not_applicable",
    "insufficient_scope_information",
    "reviewer_decision_required",
]


class ControlApplicability(SourceFreeAuditOpsModel):
    """Applicability decision for one source-free control."""

    control_id: str
    requirement_id: str
    requirement_category: str
    status: ApplicabilityStatus
    evidence_category: str
    reviewer_required: bool
    reason_codes: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-applicability-row.json")
        return payload


class ApplicabilityReport(SourceFreeAuditOpsModel):
    """Deterministic source-free applicability report."""

    engagement_id: str
    scope_id: str
    scope_hash: str
    framework_id: str
    framework_version: str
    applicability_hash: str
    controls: list[ControlApplicability]
    completeness_status: str
    risk_bucket: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-applicability.json")
        return payload


def evaluate_applicability(
    scope: CapabilityScope,
    *,
    engagement_id: str = "eng-auditops-fixture-001",
) -> ApplicabilityReport:
    """Evaluate source-free public-readiness controls for a capability scope."""

    profile = public_readiness_profile()
    assessment = assess_scope(scope)
    rows = [_row_for(scope, control) for control in profile.controls]
    rows = sorted(rows, key=lambda item: item.control_id)
    reason_codes = sorted(
        {
            code
            for row in rows
            for code in row.reason_codes
        }
        | set(assessment.reason_codes)
    )
    payload_for_hash: list[dict[str, object]] = []
    for row in rows:
        payload = row.to_public_dict()
        payload.pop("generated_at", None)
        payload_for_hash.append(payload)
    report = ApplicabilityReport(
        engagement_id=engagement_id,
        scope_id=scope.scope_id,
        scope_hash=scope.scope_hash(),
        framework_id=profile.framework_id,
        framework_version=profile.framework_version,
        applicability_hash=hash_obj(payload_for_hash),
        controls=rows,
        completeness_status=assessment.completeness_status,
        risk_bucket=assessment.risk_bucket,
        reason_codes=reason_codes,
    )
    report.to_public_dict()
    return report


def _row_for(scope: CapabilityScope, control: AuditOpsControl) -> ControlApplicability:
    category = control.requirement_category
    status: ApplicabilityStatus = "not_applicable"
    codes = ["AUDITOPS_CONTROL_NOT_APPLICABLE"]
    limitations: list[str] = []
    reviewer_required = control.reviewer_judgment_required

    if category == "secrets":
        status, codes = (
            ("applicable", ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"])
            if scope.credential_access
            else ("conditionally_applicable", ["AUDITOPS_REVIEWER_MISSING"])
        )
    elif category == "generated_code":
        status, codes = (
            ("applicable", ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"])
            if scope.code_execution or scope.agent_category == "coding-agent"
            else ("not_applicable", ["AUDITOPS_CONTROL_NOT_APPLICABLE"])
        )
    elif category in {"tool_access", "authorization"}:
        status, codes = (
            ("applicable", ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"])
            if scope.tool_use_capabilities
            else ("conditionally_applicable", ["AUDITOPS_REVIEWER_MISSING"])
        )
    elif category == "mcp":
        status, codes = (
            ("applicable", ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"])
            if scope.mcp_use
            else ("not_applicable", ["AUDITOPS_CONTROL_NOT_APPLICABLE"])
        )
    elif category == "a2a":
        status, codes = (
            ("applicable", ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"])
            if scope.a2a_use
            else ("not_applicable", ["AUDITOPS_CONTROL_NOT_APPLICABLE"])
        )
    elif category == "data_handling":
        if scope.data_sensitivity == "unknown":
            status, codes = ("insufficient_scope_information", ["AUDITOPS_INVALID_SCOPE"])
        elif scope.data_sensitivity in {"customer_sensitive", "regulated", "confidential"}:
            status, codes = ("applicable", ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"])
        else:
            status, codes = ("conditionally_applicable", ["AUDITOPS_REVIEWER_MISSING"])
    elif category == "third_party_access":
        status, codes = (
            ("applicable", ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"])
            if scope.customer_reach or scope.network_access
            else ("not_applicable", ["AUDITOPS_CONTROL_NOT_APPLICABLE"])
        )
    elif category == "prompt_injection":
        status, codes = (
            ("applicable", ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"])
            if scope.network_access or scope.tool_use_capabilities
            else ("conditionally_applicable", ["AUDITOPS_REVIEWER_MISSING"])
        )
    elif category in {"incident_response", "revocation", "monitoring"}:
        status, codes = ("applicable", ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"])

    if scope.unknown_tool_categories and status == "applicable":
        status = "reviewer_decision_required"
        codes = sorted(set([*codes, "AUDITOPS_UNSUPPORTED_CAPABILITY"]))
        limitations.append("unknown tool categories require reviewer decision")

    return ControlApplicability(
        control_id=control.control_id,
        requirement_id=control.requirement_id,
        requirement_category=category,
        status=status,
        evidence_category=control.required_evidence[0] if control.required_evidence else "evidence",
        reviewer_required=reviewer_required,
        reason_codes=codes,
        limitations=limitations,
    )
