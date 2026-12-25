"""Source-free technical offer packaging for a paid attested-runtime pilot."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class AttestedRuntimePilotOffer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    offer_id: str
    title: str
    participants: list[str]
    technical_scope: list[str]
    success_evidence: list[str]
    annual_decision: str
    commercial_status: str = "offer_only_no_customer_or_revenue_claim"
    boundary: str = "technical runtime assurance; customer and commercial decisions remain human"


def recommended_attested_runtime_pilot() -> AttestedRuntimePilotOffer:
    """Return the smallest complete v4.8 design-partner offer."""

    return AttestedRuntimePilotOffer(
        offer_id="v4.8-attested-runtime-pilot",
        title="Paid Attested Agent Runtime Pilot",
        participants=[
            "one_ai_agent_vendor",
            "one_enterprise_relying_party",
            "one_attested_or_confidential_runtime",
        ],
        technical_scope=[
            "verified_build_provenance",
            "runtime_reference_manifest",
            "one_attestation_provider",
            "attested_workload_identity",
            "one_protected_mcp_or_api_action",
            "secret_release_decision",
            "attested_execution_receipt",
            "runtime_drift_event",
            "permit_and_secret_revocation",
        ],
        success_evidence=[
            "valid_runtime_admitted",
            "modified_runtime_refused",
            "receipt_independently_verified",
            "customer_specific_work_below_thirty_percent",
        ],
        annual_decision="record_gateway_or_sdk_annual_proposal_and_decision",
    )


def attestation_frontend_routes() -> list[str]:
    return [
        "/attestation/provenance",
        "/attestation/manifest",
        "/attestation/evidence",
        "/attestation/references",
        "/attestation/verifier",
        "/attestation/identity",
        "/attestation/secrets",
        "/attestation/receipts",
        "/attestation/drift",
        "/attestation/providers",
    ]


__all__ = [
    "AttestedRuntimePilotOffer",
    "attestation_frontend_routes",
    "recommended_attested_runtime_pilot",
]
