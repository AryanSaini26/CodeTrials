"""Source-free offer for the first paid Operational Twin verification pilot."""

from pydantic import BaseModel, ConfigDict


class VerificationPilotOffer(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    offer_id: str
    participants: tuple[str, ...]
    workflow_scope: tuple[str, ...]
    required_evidence: tuple[str, ...]
    annual_decision: str
    status: str = "offer_only_no_customer_or_revenue_claim"


def recommended_verification_pilot() -> VerificationPilotOffer:
    return VerificationPilotOffer(
        offer_id="v5.0-paid-operational-twin-verification-pilot",
        participants=(
            "one_ai_agent_vendor",
            "one_enterprise_platform_security_or_reliability_team",
        ),
        workflow_scope=(
            "one_high_impact_multi_system_workflow",
            "three_to_five_participants",
            "five_to_fifteen_reviewed_properties",
        ),
        required_evidence=(
            "one_concurrency_counterexample",
            "one_fault_counterexample",
            "one_approved_guardrail_change",
            "one_signed_operational_envelope",
            "one_runtime_execution",
            "one_trace_conformance_result",
        ),
        annual_decision="record_gateway_or_sdk_purchase_decision",
    )
