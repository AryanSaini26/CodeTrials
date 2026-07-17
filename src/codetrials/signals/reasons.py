"""Signal Exchange reason codes and impact categories (v4.4).

Stable, source-free reason codes for event verification and local-policy impact, plus the impact
category vocabulary. Impact categories are *local decisions*, never remote commands: the transmitter
reports facts and only the enterprise's own policy changes enterprise access.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SignalReasonCode:
    code: str
    severity: str
    description: str

    def to_dict(self) -> dict[str, object]:
        return {"code": self.code, "severity": self.severity, "description": self.description}


SIGNAL_REASON_CODES: tuple[SignalReasonCode, ...] = (
    SignalReasonCode("SIGNAL_EVENT_VERIFIED", "info", "The Security Event Token verified."),
    SignalReasonCode("SIGNAL_SIGNATURE_INVALID", "critical", "The SET signature failed."),
    SignalReasonCode("SIGNAL_ALGORITHM_UNSUPPORTED", "high", "The SET algorithm is not allowed."),
    SignalReasonCode("SIGNAL_ISSUER_UNKNOWN", "high", "The SET issuer is not trusted."),
    SignalReasonCode("SIGNAL_KEY_UNKNOWN", "high", "The SET signing key is not trusted."),
    SignalReasonCode("SIGNAL_KEY_REVOKED", "high", "The SET signing key is revoked."),
    SignalReasonCode("SIGNAL_AUDIENCE_MISMATCH", "high", "The SET audience does not match."),
    SignalReasonCode("SIGNAL_TOKEN_TYPE_INVALID", "high", "The SET token type is wrong."),
    SignalReasonCode("SIGNAL_EVENT_EXPIRED", "medium", "The event is outside its validity window."),
    SignalReasonCode("SIGNAL_EVENT_FUTURE", "medium", "The event is future-dated beyond skew."),
    SignalReasonCode("SIGNAL_REPLAY_DETECTED", "high", "The event jti was already consumed."),
    SignalReasonCode("SIGNAL_EVENT_UNSUPPORTED", "medium", "The event type is not on the stream."),
    SignalReasonCode("SIGNAL_EVENT_MALFORMED", "high", "The event body is malformed."),
    SignalReasonCode("SIGNAL_SUBJECT_MISMATCH", "high", "The event and subject do not match."),
    SignalReasonCode("SIGNAL_STALE_SUPERSEDED", "info", "A newer event supersedes this one."),
    SignalReasonCode("SIGNAL_OUT_OF_ORDER", "medium", "The event arrived out of order."),
    SignalReasonCode("SIGNAL_CONFLICT", "medium", "The event conflicts with local state."),
    SignalReasonCode("SIGNAL_STREAM_UNAVAILABLE", "high", "The signal stream is unavailable."),
    SignalReasonCode("SIGNAL_POLICY_NO_CHANGE", "info", "Local policy makes no change."),
    SignalReasonCode("SIGNAL_POLICY_REEVALUATE", "info", "Local policy re-evaluates access."),
    SignalReasonCode("SIGNAL_POLICY_NARROW", "medium", "Local policy narrows future permits."),
    SignalReasonCode("SIGNAL_POLICY_APPROVAL", "medium", "Local policy requires human approval."),
    SignalReasonCode("SIGNAL_POLICY_REVOKE", "high", "Local policy revokes active permits."),
    SignalReasonCode("SIGNAL_POLICY_SUSPEND_PASSPORT", "high",
                     "Local policy suspends the passport."),
    SignalReasonCode("SIGNAL_POLICY_SUSPEND_ISSUER", "critical",
                     "Local policy suspends the issuer."),
    SignalReasonCode("SIGNAL_DELIVERY_BLOCKED", "high", "Delivery blocked (SSRF/unsafe endpoint)."),
    SignalReasonCode("SIGNAL_DELIVERY_DEAD_LETTER", "medium", "Delivery exhausted retries."),
    SignalReasonCode("SIGNAL_PROOF_TAMPERED", "critical", "A linked artifact failed proof verify."),
    SignalReasonCode("SIGNAL_INTERNAL_ERROR", "critical",
                     "Unexpected internal error; fail closed."),
)

_BY_CODE = {r.code: r for r in SIGNAL_REASON_CODES}


def reason(code: str) -> SignalReasonCode | None:
    return _BY_CODE.get(code)


# Local impact categories (decisions, not remote commands), least to most restrictive.
IMPACT_CATEGORIES: tuple[str, ...] = (
    "informational",
    "re_evaluate",
    "narrow_access",
    "require_approval",
    "revoke_active_permits",
    "suspend_passport",
    "issuer_quarantine",
)

_IMPACT_RANK: dict[str, int] = {name: i for i, name in enumerate(IMPACT_CATEGORIES)}


def impact_rank(category: str) -> int:
    return _IMPACT_RANK.get(category, len(IMPACT_CATEGORIES))


def most_restrictive_impact(categories: tuple[str, ...]) -> str:
    """Return the most restrictive impact category (fail closed on empty)."""
    if not categories:
        return "re_evaluate"
    return max(categories, key=impact_rank)
