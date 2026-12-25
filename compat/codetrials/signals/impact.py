"""Local policy impact, permit attenuation, and Signal Response Receipt (v4.4, Trials 035-039).

The transmitter provides facts; **only local enterprise policy changes enterprise access**. This
module extends the relying-party policy with signal-response rules, evaluates the local impact of a
verified event, attenuates or revokes affected Action Permits through the reused v4.3 revocation
store, updates *local* trust status without altering the vendor-issued passport, and emits a signed
Signal Response Receipt. A verification failure, parse failure, or internal error is **never** an
allow: an unverified event cannot change local status, and when in doubt the receiver re-checks or
narrows.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import cast

from codetrials.exchange.replay import RevocationStore
from codetrials.exchange.signing import SigningProvider
from codetrials.signals.events.registry import event_type
from codetrials.signals.reasons import impact_rank, most_restrictive_impact

# Map an impact category to a local receiver decision.
_IMPACT_TO_DECISION: dict[str, str] = {
    "informational": "no_change",
    "re_evaluate": "re_evaluate",
    "narrow_access": "narrow_future_permits",
    "require_approval": "require_human_approval",
    "revoke_active_permits": "revoke_active_permits",
    "suspend_passport": "suspend_passport",
    "issuer_quarantine": "suspend_issuer",
}
_DECISIONS_THAT_REVOKE = frozenset({
    "revoke_active_permits", "suspend_passport", "suspend_issuer"})

RESPONSE_TOKEN_TYPE = "codetrials-signal-response-receipt"


@dataclass(frozen=True, slots=True)
class SignalPolicy:
    """A relying party's local signal-response policy (source-free)."""

    policy_id: str
    # Per-event minimum impact overrides (a policy may only make impact *more* restrictive).
    overrides: dict[str, str] = field(default_factory=dict[str, str])
    # A strict policy escalates any 're_evaluate' to 'narrow_access'.
    strict: bool = False

    def policy_hash(self) -> str:
        from codetrials.exchange.common import hash_obj

        return hash_obj({"policy_id": self.policy_id, "overrides": self.overrides,
                         "strict": self.strict})


@dataclass(frozen=True, slots=True)
class ReceiverDecision:
    decision: str
    reason_codes: tuple[str, ...]
    previous_local_status: str
    new_local_status: str
    revoke: bool
    policy_hash: str
    event_type: str = ""

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": "1.0",
            "decision": self.decision,
            "reason_codes": list(self.reason_codes),
            "previous_local_status": self.previous_local_status,
            "new_local_status": self.new_local_status,
            "revoke_active_permits": self.revoke,
            "policy_hash": self.policy_hash,
            "event_type": self.event_type,
            "label": "local_demo",
        }


def evaluate_impact(
    *,
    event: dict[str, object],
    verified: bool,
    verification_reason_codes: tuple[str, ...],
    policy: SignalPolicy,
    previous_local_status: str = "admitted",
) -> ReceiverDecision:
    """Evaluate the local impact of an event. Fails closed; an unverified event never grants."""
    event_name = str(event.get("event_type", ""))
    # Fail closed: a verification failure cannot change local status; it triggers re-evaluation.
    if not verified:
        return ReceiverDecision(
            decision="re_evaluate",
            reason_codes=(*verification_reason_codes, "SIGNAL_POLICY_REEVALUATE"),
            previous_local_status=previous_local_status,
            new_local_status=previous_local_status,  # unchanged; forged event grants nothing
            revoke=False, policy_hash=policy.policy_hash(), event_type=event_name)

    entry = event_type(event_name)
    base_impact = entry.default_impact if entry else "re_evaluate"
    override = policy.overrides.get(event_name, "")
    # The most restrictive of the event default and the policy override wins.
    impacts = (base_impact, override) if override else (base_impact,)
    impact = most_restrictive_impact(impacts)
    if policy.strict and impact_rank(impact) <= impact_rank("re_evaluate"):
        impact = "narrow_access"

    decision = _IMPACT_TO_DECISION.get(impact, "re_evaluate")
    revoke = decision in _DECISIONS_THAT_REVOKE
    new_status = {
        "no_change": previous_local_status,
        "re_evaluate": "under_review",
        "narrow_future_permits": "narrowed",
        "require_human_approval": "approval_required",
        "revoke_active_permits": "revoked",
        "suspend_passport": "suspended",
        "suspend_issuer": "issuer_suspended",
    }.get(decision, "under_review")
    reason = _decision_reason(decision)
    return ReceiverDecision(
        decision=decision, reason_codes=(reason,), previous_local_status=previous_local_status,
        new_local_status=new_status, revoke=revoke, policy_hash=policy.policy_hash(),
        event_type=event_name)


def _decision_reason(decision: str) -> str:
    return {
        "no_change": "SIGNAL_POLICY_NO_CHANGE",
        "re_evaluate": "SIGNAL_POLICY_REEVALUATE",
        "narrow_future_permits": "SIGNAL_POLICY_NARROW",
        "require_human_approval": "SIGNAL_POLICY_APPROVAL",
        "revoke_active_permits": "SIGNAL_POLICY_REVOKE",
        "suspend_passport": "SIGNAL_POLICY_SUSPEND_PASSPORT",
        "suspend_issuer": "SIGNAL_POLICY_SUSPEND_ISSUER",
    }.get(decision, "SIGNAL_POLICY_REEVALUATE")


def apply_impact(
    decision: ReceiverDecision, *, revocations: RevocationStore, passport_id: str = "",
    issuer_id: str = "",
) -> RevocationStore:
    """Fold a receiver decision into the reused v4.3 revocation store (idempotent)."""
    if not decision.revoke:
        return revocations
    if decision.decision == "suspend_issuer" and issuer_id:
        return revocations.with_issuer(issuer_id)
    if passport_id:
        return revocations.with_passport(passport_id)
    return revocations


# --- Signal Response Receipt ------------------------------------------------


def build_response_receipt(
    *,
    event_hash: str,
    verified: bool,
    decision: ReceiverDecision,
    relying_party_issuer: str,
    affected_permit_bucket: str,
    provider: SigningProvider,
    decided_at: str = "2026-08-01T12:06:00Z",
) -> dict[str, object]:
    """Build a signed, source-free Signal Response Receipt."""
    receipt: dict[str, object] = {
        "schema_version": "1.0",
        "token_type": RESPONSE_TOKEN_TYPE,
        "event_hash": event_hash,
        "event_verified": verified,
        "local_policy_hash": decision.policy_hash,
        "previous_local_status": decision.previous_local_status,
        "new_local_status": decision.new_local_status,
        "affected_permit_bucket": affected_permit_bucket,
        "decision": decision.decision,
        "reason_codes": list(decision.reason_codes),
        "relying_party_issuer": relying_party_issuer,
        "decided_at": decided_at,
        "limitations": [
            "records a local receiver decision, not a remote command",
            "does not alter the vendor-issued passport",
        ],
        "label": "local_demo",
    }
    receipt["signature"] = provider.sign({k: v for k, v in receipt.items() if k != "signature"})
    return receipt


def verify_response_receipt(receipt: object, provider: SigningProvider) -> bool:
    """Independently verify a Signal Response Receipt's signature and token type. Fails closed."""
    if not isinstance(receipt, dict):
        return False
    data = cast("dict[str, object]", receipt)
    if data.get("token_type") != RESPONSE_TOKEN_TYPE:
        return False
    signature = data.get("signature")
    if not isinstance(signature, str):
        return False
    signed = {k: v for k, v in data.items() if k != "signature"}
    return provider.verify(signed, signature)
