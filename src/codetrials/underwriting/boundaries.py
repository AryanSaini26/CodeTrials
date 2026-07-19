"""v4.7 underwriting regulated-activity boundary and commercial gates."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal, cast

from pydantic import BaseModel, ConfigDict, Field, field_validator

from codetrials.underwriting.models import (
    SourceFreeUnderwritingModel,
    UnderwritingCommercialState,
)
from codetrials.underwriting.privacy import assert_underwriting_public_artifact

UNDERWRITING_BOUNDARY: dict[str, object] = {
    "schema_version": "4.7",
    "may_do": [
        "standardize_agent_risk_submissions",
        "verify_technical_evidence",
        "normalize_exposure_categories",
        "summarize_incident_and_near_miss_categories",
        "evaluate_against_participant_configured_appetite",
        "recommend_referral_or_evidence_conditions",
        "monitor_required_control_conditions",
        "summarize_portfolio_concentration_categories",
        "package_source_free_evidence_for_authorized_review",
    ],
    "must_not_do": [
        "quote_coverage",
        "bind_coverage",
        "sell_or_distribute_insurance",
        "calculate_legally_actionable_premiums",
        "recommend_coverage",
        "approve_or_decline_applicants",
        "make_claim_outcomes",
        "provide_actuarial_opinions",
        "act_as_carrier_broker_mga_reinsurer_or_regulator",
        "guarantee_insurance_availability",
    ],
    "decision_owner": (
        "insured, insurer, broker, MGA, reinsurer, or authorized underwriter retains every "
        "binding decision"
    ),
    "reason_codes": ["UNDERWRITING_BOUNDARY_ENFORCED"],
    "privacy": "source-free v4.7 underwriting boundary",
}


class UnderwritingCommercialEvidence(BaseModel):
    """Source-free counters and flags for observed v4.7 commercial evidence."""

    model_config = ConfigDict(extra="forbid")

    broker_conversations: int = Field(default=0, ge=0)
    mga_conversations: int = Field(default=0, ge=0)
    insurer_conversations: int = Field(default=0, ge=0)
    reinsurer_conversations: int = Field(default=0, ge=0)
    agent_vendor_insurance_questions: int = Field(default=0, ge=0)
    underwriting_evidence_requests: int = Field(default=0, ge=0)
    incident_data_requests: int = Field(default=0, ge=0)
    paid_assessment_interest: bool = False
    data_sharing_interest: bool = False
    qualified_underwriting_partner: bool = False
    signed_evidence_pilot: bool = False
    payment_commitment: bool = False
    live_monitoring_requested: bool = False
    portfolio_analysis_requested: bool = False
    annual_workbench_proposed: bool = False
    annual_workbench_signed: bool = False
    second_qualified_opportunity: bool = False
    commercial_validation_failed: bool = False


class UnderwritingCommercialStateResult(SourceFreeUnderwritingModel):
    """Commercial state result that technical completion cannot fabricate."""

    state: UnderwritingCommercialState
    reason_codes: list[str]
    technical_completion_can_advance_state: Literal[False] = False
    next_human_action: str


class UnderwritingFeatureMapping(BaseModel):
    """Feature-scope mapping for v4.7 underwriting work."""

    model_config = ConfigDict(extra="forbid")

    feature_id: str
    mapping_kind: Literal[
        "insurer_or_broker_evidence_request",
        "underwriting_workflow",
        "renewal_monitoring_requirement",
        "incident_data_requirement",
        "paid_pilot_blocker",
        "regulatory_or_standards_requirement",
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


def underwriting_boundary() -> dict[str, object]:
    """Return the source-free v4.7 underwriting boundary."""

    assert_underwriting_public_artifact(UNDERWRITING_BOUNDARY, source="underwriting-boundary.json")
    return dict(UNDERWRITING_BOUNDARY)


def assert_underwriting_activity_allowed(payload: object, *, source: str) -> None:
    """Raise when a public artifact crosses into regulated insurance activity."""

    assert_underwriting_public_artifact(payload, source=source)


def evaluate_underwriting_commercial_state(
    evidence: UnderwritingCommercialEvidence,
) -> UnderwritingCommercialStateResult:
    """Return the highest v4.7 commercial state supported by observed human evidence."""

    if evidence.commercial_validation_failed:
        state: UnderwritingCommercialState = "commercial_validation_failed"
        codes = ["UNDERWRITING_FIXTURE_RESEARCH_ONLY"]
        next_action = "narrow or stop the underwriting evidence offer"
    elif evidence.annual_workbench_signed and evidence.second_qualified_opportunity:
        state = "commercially_proven"
        codes = ["UNDERWRITING_BOUNDARY_ENFORCED"]
        next_action = "scale only with repeatable partner demand and explicit boundaries"
    elif evidence.annual_workbench_signed:
        state = "annual_workbench_signed"
        codes = ["UNDERWRITING_BOUNDARY_ENFORCED"]
        next_action = "record a second qualified opportunity"
    elif evidence.annual_workbench_proposed:
        state = "annual_workbench_proposed"
        codes = ["UNDERWRITING_BOUNDARY_ENFORCED"]
        next_action = "obtain annual workbench purchase decision"
    elif evidence.portfolio_analysis_requested:
        state = "portfolio_pilot"
        codes = ["UNDERWRITING_BOUNDARY_ENFORCED"]
        next_action = "complete portfolio evidence pilot with source-free outputs"
    elif evidence.live_monitoring_requested:
        state = "live_monitoring_pilot"
        codes = ["UNDERWRITING_BOUNDARY_ENFORCED"]
        next_action = "run a monitored evidence cycle without binding decisions"
    elif evidence.signed_evidence_pilot and evidence.payment_commitment:
        state = "paid_evidence_pilot"
        codes = ["UNDERWRITING_BOUNDARY_ENFORCED"]
        next_action = "complete the paid underwriting evidence pilot"
    elif evidence.qualified_underwriting_partner:
        state = "qualified_underwriting_partner"
        codes = ["UNDERWRITING_BOUNDARY_ENFORCED"]
        next_action = "secure a paid source-free evidence pilot"
    elif _discovery_count(evidence) >= 5:
        state = "partner_discovery"
        codes = ["UNDERWRITING_BOUNDARY_ENFORCED"]
        next_action = "qualify one broker, MGA, insurer, or reinsurer evidence partner"
    elif (
        evidence.underwriting_evidence_requests > 0
        or evidence.agent_vendor_insurance_questions > 0
        or evidence.paid_assessment_interest
        or evidence.data_sharing_interest
    ):
        state = "underwriting_offer_ready"
        codes = ["UNDERWRITING_BOUNDARY_ENFORCED"]
        next_action = "convert observed evidence request into a scoped pilot"
    else:
        state = "fixture_research"
        codes = ["UNDERWRITING_FIXTURE_RESEARCH_ONLY"]
        next_action = (
            "Interview brokers, MGAs, insurers, reinsurers, and AI-agent vendors about "
            "source-free technical evidence requests."
        )
    result = UnderwritingCommercialStateResult(
        state=state,
        reason_codes=codes,
        next_human_action=next_action,
    )
    assert_underwriting_public_artifact(
        result.model_dump(mode="json"),
        source="underwriting-commercial-state.json",
    )
    return result


def evaluate_underwriting_feature_mapping(
    mapping: UnderwritingFeatureMapping,
) -> dict[str, object]:
    """Allow only features grounded in observed v4.7 underwriting workflows."""

    allowed = mapping.mapping_kind != "none" and mapping.approval_status == "approved"
    payload: dict[str, object] = {
        "schema_version": "4.7",
        "feature_id": mapping.feature_id,
        "decision": "feature_allowed" if allowed else "deferred_by_scope",
        "mapping_kind": mapping.mapping_kind,
        "mapped_category": mapping.mapped_category or "unmapped",
        "approval_status": mapping.approval_status,
        "reason_codes": (
            ["UNDERWRITING_FEATURE_ALLOWED"]
            if allowed
            else ["UNDERWRITING_FEATURE_DEFERRED_BY_SCOPE"]
        ),
        "privacy": "source-free underwriting feature gate",
    }
    assert_underwriting_public_artifact(payload, source="underwriting-feature-gate.json")
    return payload


def load_observed_underwriting_evidence(repo_root: Path) -> UnderwritingCommercialEvidence | None:
    """Load private observed market evidence without exposing private contents."""

    path = repo_root / ".codetrials" / "underwriting" / "private" / "commercial-evidence.json"
    if not path.is_file():
        return None
    raw: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        return None
    raw_mapping = cast("dict[str, object]", raw)
    public_keys: dict[str, object] = {}
    for key in UnderwritingCommercialEvidence.model_fields:
        if key in raw_mapping:
            public_keys[key] = raw_mapping[key]
    return UnderwritingCommercialEvidence.model_validate(public_keys)


def _discovery_count(evidence: UnderwritingCommercialEvidence) -> int:
    return (
        evidence.broker_conversations
        + evidence.mga_conversations
        + evidence.insurer_conversations
        + evidence.reinsurer_conversations
    )
