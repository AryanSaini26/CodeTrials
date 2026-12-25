"""Operational Envelope binding invalidation."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.twin.envelope.schema import OperationalEnvelope


class EnvelopeBindingContext(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    transaction_plan_hash: str
    model_hash: str
    property_hashes: tuple[str, ...]
    participant_contract_hashes: tuple[str, ...]
    authority_hash: str
    policy_hash: str
    attested_runtime_identity_hash: str = ""


def envelope_invalidation_reasons(
    envelope: OperationalEnvelope,
    context: EnvelopeBindingContext,
) -> tuple[str, ...]:
    checks = (
        (
            "TWIN_ENVELOPE_PLAN_CHANGED",
            envelope.transaction_plan_hash,
            context.transaction_plan_hash,
        ),
        ("TWIN_ENVELOPE_MODEL_CHANGED", envelope.model_hash, context.model_hash),
        (
            "TWIN_ENVELOPE_PROPERTIES_CHANGED",
            envelope.property_hashes,
            tuple(sorted(set(context.property_hashes))),
        ),
        (
            "TWIN_ENVELOPE_PARTICIPANTS_CHANGED",
            envelope.participant_contract_hashes,
            tuple(sorted(set(context.participant_contract_hashes))),
        ),
        ("TWIN_ENVELOPE_AUTHORITY_CHANGED", envelope.authority_hash, context.authority_hash),
        ("TWIN_ENVELOPE_POLICY_CHANGED", envelope.policy_hash, context.policy_hash),
    )
    reasons = [reason for reason, expected, observed in checks if expected != observed]
    if (
        envelope.attested_runtime_identity_hash
        and envelope.attested_runtime_identity_hash
        != context.attested_runtime_identity_hash
    ):
        reasons.append("TWIN_ENVELOPE_RUNTIME_IDENTITY_MISMATCH")
    return tuple(reasons)
