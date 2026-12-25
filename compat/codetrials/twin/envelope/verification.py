"""Independent Operational Envelope verification."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import SigningProvider
from codetrials.twin.envelope.schema import OperationalEnvelope


class EnvelopeVerification(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    valid: bool
    status: str
    reason_codes: tuple[str, ...]
    envelope_hash: str


def verify_operational_envelope(
    envelope: OperationalEnvelope,
    provider: SigningProvider,
    *,
    now: str,
) -> EnvelopeVerification:
    reasons: list[str] = []
    if envelope.envelope_hash != hash_obj(envelope.binding_payload()):
        reasons.append("TWIN_ENVELOPE_HASH_MISMATCH")
    if not provider.verify(envelope.signed_payload(), envelope.signature):
        reasons.append("TWIN_ENVELOPE_SIGNATURE_INVALID")
    if envelope.signer.get("algorithm") != provider.algorithm():
        reasons.append("TWIN_ENVELOPE_SIGNER_MISMATCH")
    if now < envelope.issued_at:
        reasons.append("TWIN_ENVELOPE_NOT_YET_VALID")
    if now >= envelope.expires_at:
        reasons.append("TWIN_ENVELOPE_STALE")
    status = (
        "stale"
        if "TWIN_ENVELOPE_STALE" in reasons
        else ("valid" if not reasons else "invalid")
    )
    return EnvelopeVerification(
        valid=not reasons,
        status=status,
        reason_codes=tuple(reasons),
        envelope_hash=envelope.envelope_hash,
    )
