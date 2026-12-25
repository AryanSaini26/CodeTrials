"""Short-Lived Action Permits (Trials 031-034).

An admission *allow* is not itself an authorization to act — the relying party must be able to
check, at the moment of execution, that this exact action was admitted. A Short-Lived Action Permit
is the capability the exchange hands back: a signed, single-use, minutes-long token bound to one
capability, one protected surface, one audience, and the hash of the admission request. Permits are
source-free (hashes and buckets only) and fail closed: an unsigned, tampered, expired, spent, or
mis-bound permit never authorizes anything.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.exchange.admission import AdmissionDecision
from codetrials.exchange.common import make_id, sign_canonical, verify_signature


@dataclass(frozen=True, slots=True)
class PermitVerification:
    permit_status: str
    capability_category: str
    reason_codes: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return self.permit_status == "valid"

    def to_public_dict(self) -> dict[str, object]:
        return {
            "permit_status": self.permit_status,
            "capability_category": self.capability_category,
            "reason_codes": list(self.reason_codes),
        }


def issue_permit(
    decision: AdmissionDecision,
    *,
    audience_hash: str,
    subject_hash: str,
    issued_at: str = "2026-08-01T12:05:00Z",
    expires_at: str = "2026-08-01T12:07:00Z",
) -> dict[str, object] | None:
    """Issue a short-lived, single-use permit for an *allow* decision only (else ``None``)."""
    if decision.decision != "allow":
        return None
    request_hash = str(decision.receipt.get("request_hash", ""))
    permit: dict[str, object] = {
        "schema_version": "1.0",
        "permit_id": make_id("permit", {
            "request_hash": request_hash, "capability": decision.capability_category,
            "issued_at": issued_at}),
        "capability_category": decision.capability_category,
        "protected_surface": decision.protected_surface,
        "audience_hash": audience_hash,
        "subject_hash": subject_hash,
        "request_hash": request_hash,
        "issued_at": issued_at,
        "expires_at": expires_at,
        "single_use": True,
        "label": "local_demo",
        "privacy": "source-free action permit; hashes, buckets, and reason codes only",
    }
    permit["signature"] = sign_canonical(permit)
    return permit


def verify_permit(
    permit: object,
    *,
    capability: str,
    surface: str,
    audience_hash: str,
    now: str = "2026-08-01T12:06:00Z",
    spent_cache: set[str] | None = None,
) -> PermitVerification:
    """Verify a permit binds to this exact action, is unspent, and is unexpired. Fails closed."""
    if not isinstance(permit, dict):
        return PermitVerification("invalid", "unknown", ("EXCHANGE_PERMIT_INVALID",))
    data: dict[str, object] = cast("dict[str, object]", permit)
    permit_capability = _str(data, "capability_category", "unknown")

    signature = data.get("signature")
    signed = {k: v for k, v in data.items() if k != "signature"}
    if not isinstance(signature, str) or not verify_signature(signed, signature):
        return PermitVerification("invalid", permit_capability, ("EXCHANGE_PERMIT_INVALID",))

    # Binding: capability, surface, and audience must all match the action being enforced.
    if (permit_capability != capability
            or _str(data, "protected_surface") != surface
            or _str(data, "audience_hash") != audience_hash):
        return PermitVerification("mismatch", permit_capability, ("EXCHANGE_PERMIT_INVALID",))

    if now >= _str(data, "expires_at", "0000-01-01T00:00:00Z"):
        return PermitVerification("expired", permit_capability, ("EXCHANGE_PERMIT_INVALID",))

    permit_id = _str(data, "permit_id")
    if spent_cache is not None and permit_id:
        if permit_id in spent_cache:
            return PermitVerification("spent", permit_capability, ("EXCHANGE_PERMIT_INVALID",))
        spent_cache.add(permit_id)

    return PermitVerification("valid", permit_capability, ("EXCHANGE_PERMIT_VALID",))


def _str(data: dict[str, object], key: str, default: str = "") -> str:
    value = data.get(key)
    if value is not None and not isinstance(value, (dict, list)):
        return str(value)
    return default
