"""Source-free commercial offer for the first paid transaction pilot."""

from pydantic import BaseModel, ConfigDict


class TransactionPilotOffer(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    offer_id: str
    participants: list[str]
    workflow_scope: list[str]
    required_tests: list[str]
    outcome_evidence: list[str]
    annual_decision: str
    status: str = "offer_only_no_customer_or_revenue_claim"


def recommended_transaction_pilot() -> TransactionPilotOffer:
    return TransactionPilotOffer(
        offer_id="v4.9-paid-verifiable-agent-transaction-pilot",
        participants=["one_ai_agent_vendor", "one_enterprise_platform_team"],
        workflow_scope=[
            "one_multi_system_workflow",
            "three_to_five_participant_systems",
            "one_irreversible_boundary",
            "one_human_approval",
        ],
        required_tests=[
            "duplicate_delivery",
            "unknown_outcome",
            "compensation",
            "coordinator_crash",
        ],
        outcome_evidence=["one_signed_transaction_outcome_receipt"],
        annual_decision="record_gateway_or_sdk_purchase_decision",
    )

