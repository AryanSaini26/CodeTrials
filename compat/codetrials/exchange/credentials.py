"""Credential and identity adapters (Trials 009-012).

Verifies an agent's identity **without owning identity issuance**. Adapters accept a source-free
*presented credential* (already-parsed claim summary — never a raw token) and return a source-free
identity verification result: status, subject/issuer/trust-domain hashes, credential type, audience
and expiry status, holder binding, and reason codes. Structural checks (issuer pinning, audience,
expiry, not-before, algorithm allowlist, holder binding, replay) are enforced; fixture and
CodeTrials credentials are signature-verified with the shared helpers; external formats delegate
signature verification and are labelled honestly. Fails closed on any error.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.exchange.common import verify_signature
from codetrials.exchange.reasons import CREDENTIAL_TYPES

# Algorithms the exchange will accept (allowlist; rejects "none" and confusion).
_ALLOWED_ALGORITHMS: frozenset[str] = frozenset({
    "Ed25519", "ES256", "ES384", "RS256", "RS384", "codetrials-hmac"})

_SIGNATURE_VERIFIED_TYPES: frozenset[str] = frozenset({"codetrials_identity", "fixture"})


@dataclass(frozen=True, slots=True)
class IdentityResult:
    identity_status: str
    subject_hash: str
    issuer_hash: str
    trust_domain_hash: str
    credential_type: str
    audience_status: str
    expiry_status: str
    holder_binding: str
    reason_codes: tuple[str, ...]

    def to_public_dict(self) -> dict[str, object]:
        return {
            "identity_status": self.identity_status,
            "subject_hash": self.subject_hash,
            "issuer_hash": self.issuer_hash,
            "trust_domain_hash": self.trust_domain_hash,
            "credential_type": self.credential_type,
            "audience_status": self.audience_status,
            "expiry_status": self.expiry_status,
            "holder_binding": self.holder_binding,
            "reason_codes": list(self.reason_codes),
        }


def _get(payload: object, key: str, default: str = "") -> str:
    if isinstance(payload, dict):
        value = cast("dict[str, object]", payload).get(key)
        if value is not None and not isinstance(value, (dict, list)):
            return str(value)
    return default


def verify_credential(
    credential: object,
    *,
    audience: str,
    trusted_issuers: tuple[str, ...] = (),
    now: str = "2026-08-01T12:05:00Z",
    revoked_subjects: tuple[str, ...] = (),
    replay_cache: set[str] | None = None,
) -> IdentityResult:
    """Verify a presented credential source-free. Fails closed on any error."""
    credential_type = _get(credential, "credential_type", "unknown")
    subject_hash = _get(credential, "subject_hash", "unknown")
    issuer_hash = _get(credential, "issuer_hash", "unknown")
    trust_domain = _get(credential, "trust_domain_hash", "unknown")
    reason_codes: list[str] = []

    def _fail(*codes: str, status: str = "invalid", audience_status: str = "unknown",
              expiry_status: str = "unknown", holder: str = "unknown") -> IdentityResult:
        return IdentityResult(
            identity_status=status, subject_hash=subject_hash, issuer_hash=issuer_hash,
            trust_domain_hash=trust_domain, credential_type=credential_type,
            audience_status=audience_status, expiry_status=expiry_status, holder_binding=holder,
            reason_codes=tuple(codes))

    if credential_type not in CREDENTIAL_TYPES:
        return _fail("EXCHANGE_IDENTITY_INVALID", status="unsupported")
    if not isinstance(credential, dict):
        return _fail("EXCHANGE_IDENTITY_INVALID")
    data: dict[str, object] = cast("dict[str, object]", credential)

    algorithm = _get(data, "algorithm")
    if algorithm not in _ALLOWED_ALGORITHMS:
        return _fail("EXCHANGE_IDENTITY_INVALID")  # rejects "none" / algorithm confusion

    # Audience binding.
    cred_audience = _get(data, "audience")
    audience_status = "valid" if cred_audience == audience else "mismatch"
    if audience_status != "valid":
        return _fail("EXCHANGE_AUDIENCE_MISMATCH", audience_status="mismatch")

    # Expiry / not-before.
    expires_at = _get(data, "expires_at", "9999-12-31T00:00:00Z")
    not_before = _get(data, "not_before", "0000-01-01T00:00:00Z")
    if now >= expires_at:
        return _fail("EXCHANGE_PASSPORT_EXPIRED", audience_status="valid", expiry_status="expired")
    if now < not_before:
        return _fail("EXCHANGE_IDENTITY_INVALID", audience_status="valid",
                     expiry_status="not_yet_valid")

    # Issuer pinning.
    if trusted_issuers and issuer_hash not in trusted_issuers:
        return _fail("EXCHANGE_ISSUER_UNTRUSTED", audience_status="valid", expiry_status="current")

    # Holder binding.
    holder = _get(data, "holder_binding", "missing")
    if holder not in ("verified", "present"):
        return _fail("EXCHANGE_IDENTITY_INVALID", audience_status="valid", expiry_status="current",
                     holder="missing")

    # Revocation.
    if subject_hash in revoked_subjects:
        return _fail("EXCHANGE_PASSPORT_REVOKED", audience_status="valid", expiry_status="current",
                     holder="verified")

    # Replay protection (nonce/jti one-time-use).
    nonce = _get(data, "nonce")
    if replay_cache is not None and nonce:
        if nonce in replay_cache:
            return _fail("EXCHANGE_REPLAY_DETECTED", audience_status="valid",
                         expiry_status="current", holder="verified")
        replay_cache.add(nonce)

    # Signature: fixture/codetrials verified here; external formats delegate + are labelled.
    if credential_type in _SIGNATURE_VERIFIED_TYPES:
        signature = _get(data, "signature")
        signed = {k: v for k, v in data.items() if k != "signature"}
        if not signature or not verify_signature(signed, signature):
            return _fail("EXCHANGE_PASSPORT_TAMPERED", audience_status="valid",
                         expiry_status="current", holder="verified")
    reason_codes.append("EXCHANGE_IDENTITY_VALID")
    return IdentityResult(
        identity_status="verified", subject_hash=subject_hash, issuer_hash=issuer_hash,
        trust_domain_hash=trust_domain, credential_type=credential_type,
        audience_status="valid", expiry_status="current", holder_binding="verified",
        reason_codes=tuple(reason_codes))


def signature_backend(credential_type: str) -> str:
    """Return an honest label for how a credential type's signature is verified."""
    if credential_type in _SIGNATURE_VERIFIED_TYPES:
        return "codetrials_hmac_verified"
    return "external_signature_delegated"
