"""AuditOps authority boundary, commercial states, and feature gate."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from codetrials.auditops.models import AuditOpsCommercialState, SourceFreeAuditOpsModel
from codetrials.auditops.privacy import assert_auditops_public_artifact

AUTHORITY_BOUNDARY: dict[str, object] = {
    "schema_version": "4.6",
    "may_do": [
        "technical_testing",
        "readiness_results",
        "signed_technical_testing_records",
        "buyer_verifiable_source_free_outputs",
    ],
    "must_not_do": [
        "issue_certifications",
        "claim_accreditation",
        "express_automated_audit_opinions",
        "provide_legal_conclusions",
        "price_or_bind_insurance",
        "automatic_enterprise_approval",
    ],
    "reason_codes": ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
    "privacy": "source-free authority boundary",
}


class AuditOpsCommercialEvidence(BaseModel):
    """Source-free counts for observed v4.6 commercial evidence."""

    model_config = ConfigDict(extra="forbid")

    auditor_or_consultancy_interviews: int = Field(default=0, ge=0)
    vendor_interviews: int = Field(default=0, ge=0)
    qualified_assurance_partner: bool = False
    qualified_vendor: bool = False
    signed_readiness_assessment: bool = False
    payment_commitment: bool = False
    assessment_started: bool = False
    assessment_completed: bool = False
    retest_completed: bool = False
    partner_workspace_proposal: bool = False
    recurring_contract_decision: bool = False
    reference_permission: bool = False
    second_qualified_opportunity: bool = False
    commercial_validation_failed: bool = False


class AuditOpsCommercialStateResult(SourceFreeAuditOpsModel):
    """Commercial mode result that technical checks cannot fabricate."""

    state: AuditOpsCommercialState
    reason_codes: list[str]
    technical_completion_can_advance_state: Literal[False] = False
    next_human_action: str


class AuditOpsFeatureMapping(BaseModel):
    """Source-free v4.6 feature-freeze mapping."""

    model_config = ConfigDict(extra="forbid")

    feature_id: str
    mapping_kind: Literal[
        "technical_testing_requirement",
        "reviewer_workflow",
        "readiness_assessment_blocker",
        "paying_partner_request",
        "published_framework_update",
        "none",
    ]
    mapped_category: str | None = None
    approval_status: Literal["unreviewed", "approved", "rejected"] = "unreviewed"

    @field_validator("feature_id")
    @classmethod
    def compact_public_id(cls, value: str) -> str:
        if not value or any(ch.isspace() for ch in value):
            raise ValueError("feature_id must be compact source-free text")
        return value


def authority_boundary() -> dict[str, object]:
    """Return the source-free AuditOps authority boundary."""

    assert_auditops_public_artifact(AUTHORITY_BOUNDARY, source="auditops-authority.json")
    return dict(AUTHORITY_BOUNDARY)


def evaluate_commercial_state(
    evidence: AuditOpsCommercialEvidence,
) -> AuditOpsCommercialStateResult:
    """Return the highest v4.6 commercial state supported by observed evidence."""

    if evidence.commercial_validation_failed:
        state: AuditOpsCommercialState = "commercial_validation_failed"
        codes = ["AUDITOPS_FIXTURE_RESEARCH_ONLY"]
        next_action = "decide whether to narrow or stop the AuditOps offer"
    elif evidence.recurring_contract_decision and evidence.second_qualified_opportunity:
        state = "commercially_proven"
        codes = ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"]
        next_action = "scale only with partner reuse and low customer-specific work"
    elif evidence.recurring_contract_decision:
        state = "recurring_workspace_signed"
        codes = ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"]
        next_action = "record second similar opportunity"
    elif evidence.partner_workspace_proposal:
        state = "recurring_workspace_proposed"
        codes = ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"]
        next_action = "obtain recurring workspace purchase decision"
    elif evidence.assessment_completed and evidence.retest_completed:
        state = "technical_testing_completed"
        codes = ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"]
        next_action = "propose recurring partner workspace"
    elif evidence.assessment_started:
        state = "partner_pilot_active"
        codes = ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"]
        next_action = "complete assessment, remediation, and re-test"
    elif evidence.payment_commitment or evidence.signed_readiness_assessment:
        state = "paid_readiness_assessment"
        codes = ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"]
        next_action = "start the paid readiness assessment"
    elif evidence.qualified_assurance_partner and evidence.qualified_vendor:
        state = "qualified_partner"
        codes = ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"]
        next_action = "sell signed readiness assessment"
    elif evidence.auditor_or_consultancy_interviews >= 5 or evidence.vendor_interviews >= 5:
        state = "partner_discovery"
        codes = ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"]
        next_action = "qualify one assurance partner and one vendor"
    else:
        state = "fixture_research"
        codes = ["AUDITOPS_FIXTURE_RESEARCH_ONLY"]
        next_action = (
            "Contact five AI assurance or security consulting firms and five AI-agent vendors "
            "to sell the first paid CodeTrials Agent Technical Assurance Readiness Assessment."
        )
    result = AuditOpsCommercialStateResult(
        state=state,
        reason_codes=codes,
        next_human_action=next_action,
    )
    assert_auditops_public_artifact(result.model_dump(mode="json"), source="auditops-state.json")
    return result


def evaluate_feature_mapping(mapping: AuditOpsFeatureMapping) -> dict[str, object]:
    """Enforce v4.6 feature-freeze mapping."""

    allowed = mapping.mapping_kind != "none" and mapping.approval_status == "approved"
    payload: dict[str, object] = {
        "schema_version": "4.6",
        "feature_id": mapping.feature_id,
        "decision": "feature_allowed" if allowed else "deferred_by_scope",
        "mapping_kind": mapping.mapping_kind,
        "mapped_category": mapping.mapped_category or "unmapped",
        "approval_status": mapping.approval_status,
        "reason_codes": (
            ["AUDITOPS_FEATURE_ALLOWED"]
            if allowed
            else ["AUDITOPS_FEATURE_DEFERRED_BY_SCOPE"]
        ),
        "privacy": "source-free AuditOps feature gate",
    }
    assert_auditops_public_artifact(payload, source="auditops-feature-gate.json")
    return payload

