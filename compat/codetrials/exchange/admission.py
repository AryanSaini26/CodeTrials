"""Admission engine and signed Decision Receipts (Trials 026-030).

The admission engine is where identity, authority, and the Assurance Passport meet a relying-party
policy for one specific action. It answers a single question — *should this agent be admitted to
perform this capability on this protected surface, right now?* — and emits an Admission Decision
plus a signed, source-free Decision Receipt that any party can verify independently. Every gate
fails closed: a missing, invalid, expired, revoked, tampered, replayed, or out-of-audience input can
ever narrow the decision, never widen it. The most restrictive contributing decision always wins.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.exchange.authority import AuthorityEnvelope, covers_capability
from codetrials.exchange.common import hash_obj, sign_canonical
from codetrials.exchange.credentials import IdentityResult
from codetrials.exchange.passport import PassportVerification
from codetrials.exchange.policy import RelyingPartyPolicy, evaluate_policy
from codetrials.exchange.reasons import (
    CAPABILITY_CATEGORIES,
    PROTECTED_SURFACES,
    worst_decision,
)


@dataclass(frozen=True, slots=True)
class AdmissionRequest:
    request_id: str
    audience: str
    capability_category: str
    protected_surface: str
    nonce: str = ""
    requested_at: str = "2026-08-01T12:05:00Z"

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": "1.0",
            "request_id": self.request_id,
            "audience": self.audience,
            "capability_category": self.capability_category,
            "protected_surface": self.protected_surface,
            "requested_at": self.requested_at,
        }

    def request_hash(self) -> str:
        return hash_obj(self.to_public_dict())


@dataclass(frozen=True, slots=True)
class AdmissionDecision:
    decision: str
    capability_category: str
    protected_surface: str
    reason_codes: tuple[str, ...]
    receipt: dict[str, object]

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": "1.0",
            "decision": self.decision,
            "capability_category": self.capability_category,
            "protected_surface": self.protected_surface,
            "reason_codes": list(self.reason_codes),
            "receipt": self.receipt,
        }


def admit(
    request: AdmissionRequest,
    *,
    identity: IdentityResult,
    authority: AuthorityEnvelope,
    passport: PassportVerification,
    policy: RelyingPartyPolicy,
    replay_cache: set[str] | None = None,
) -> AdmissionDecision:
    """Decide whether to admit one action and emit a signed Decision Receipt. Fails closed."""
    decisions: list[str] = []
    reason_codes: list[str] = []

    def _finish() -> AdmissionDecision:
        decision = worst_decision(tuple(decisions), default="deny")
        codes = tuple(dict.fromkeys(reason_codes))
        return AdmissionDecision(
            decision=decision, capability_category=request.capability_category,
            protected_surface=request.protected_surface, reason_codes=codes,
            receipt=_build_receipt(request, decision, codes, identity, passport))

    capability = request.capability_category
    surface = request.protected_surface

    # Structural validity (unknown category/surface can never be admitted).
    if capability not in CAPABILITY_CATEGORIES or surface not in PROTECTED_SURFACES:
        decisions.append("deny")
        reason_codes.append("EXCHANGE_INSUFFICIENT_EVIDENCE")
        return _finish()

    # Audience binding across request, passport, and policy.
    if request.audience != policy.audience:
        decisions.append("deny")
        reason_codes.append("EXCHANGE_AUDIENCE_MISMATCH")
        return _finish()

    # Replay protection (one-time-use request nonce).
    if replay_cache is not None and request.nonce:
        if request.nonce in replay_cache:
            decisions.append("deny")
            reason_codes.append("EXCHANGE_REPLAY_DETECTED")
            return _finish()
        replay_cache.add(request.nonce)

    # Identity gate.
    if identity.identity_status != "verified":
        decisions.append("deny")
        reason_codes.append("EXCHANGE_IDENTITY_INVALID")
        return _finish()

    # Authority gate — the delegated authority must cover the requested capability.
    if authority.authority_status != "valid" or not covers_capability(authority, capability):
        decisions.append("deny")
        reason_codes.append("EXCHANGE_AUTHORITY_INSUFFICIENT")
        return _finish()

    # Passport gate.
    if policy.require_passport:
        passport_decision = _passport_gate(passport, capability, reason_codes)
        decisions.append(passport_decision)
        if passport_decision == "deny":
            return _finish()

    # Relying-party policy gate.
    evaluation = evaluate_policy(
        policy, capability=capability, surface=surface, posture=passport.posture,
        delegation_depth=authority.delegation_depth_bucket)
    decisions.append(evaluation.decision)
    reason_codes.extend(evaluation.reason_codes)

    return _finish()


def _passport_gate(
    passport: PassportVerification, capability: str, reason_codes: list[str],
) -> str:
    status = passport.passport_status
    if status in ("tampered", "revoked"):
        reason_codes.append(
            "EXCHANGE_PASSPORT_TAMPERED" if status == "tampered" else "EXCHANGE_PASSPORT_REVOKED")
        return "deny"
    if status == "expired":
        reason_codes.append("EXCHANGE_PASSPORT_EXPIRED")
        return "insufficient_evidence"
    if status == "insufficient_evidence":
        reason_codes.append("EXCHANGE_EVIDENCE_STALE")
        return "insufficient_evidence"
    # status == "valid": the passport posture must cover the capability.
    if capability in passport.approved_categories:
        reason_codes.append("EXCHANGE_PASSPORT_VALID")
        return "allow"
    if capability in passport.approval_required_categories:
        reason_codes.append("EXCHANGE_APPROVAL_REQUIRED")
        return "require_approval"
    reason_codes.append("EXCHANGE_CAPABILITY_NOT_ALLOWED")
    return "deny"


def _build_receipt(
    request: AdmissionRequest, decision: str, reason_codes: tuple[str, ...],
    identity: IdentityResult, passport: PassportVerification,
) -> dict[str, object]:
    receipt: dict[str, object] = {
        "schema_version": "1.0",
        "request_hash": request.request_hash(),
        "decision": decision,
        "capability_category": request.capability_category,
        "protected_surface": request.protected_surface,
        "subject_hash": identity.subject_hash,
        "issuer_hash": identity.issuer_hash,
        "posture": passport.posture,
        "reason_codes": list(reason_codes),
        "decided_at": request.requested_at,
        "label": "local_demo",
        "privacy": "source-free decision receipt; hashes, buckets, and reason codes only",
        "limitations": [
            "receipt_records_admission_decision_not_downstream_execution",
            "no_security_guarantee_or_compliance_certification",
        ],
    }
    receipt["signature"] = sign_canonical(receipt)
    return receipt


def verify_receipt(receipt: object) -> bool:
    """Independently verify a Decision Receipt's signature (source-free, offline)."""
    from codetrials.exchange.common import verify_signature

    if not isinstance(receipt, dict):
        return False
    data: dict[str, object] = cast("dict[str, object]", receipt)
    signature = data.get("signature")
    if not isinstance(signature, str):
        return False
    signed = {k: v for k, v in data.items() if k != "signature"}
    return verify_signature(signed, signature)
