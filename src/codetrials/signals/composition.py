"""MCP / GitHub / A2A enforcement composition (v4.4, Trials 040-043).

CodeTrials assurance is an *additional* gate, not the authoritative one. MCP Enterprise-Managed
Authorization (and the enterprise IdP) remains the authoritative identity/access gate; A2A Agent
Cards are external identity/capability inputs bound by verified hash. When a signal arrives, each
authoritative input and the CodeTrials assurance impact are composed and **the most restrictive
result always wins** — a valid passport can never bypass a failed authorization, and a valid token
can never bypass failed assurance. A missing/unavailable signal fails closed to re-evaluation.
"""

from __future__ import annotations

from dataclasses import dataclass

# Ordered access outcomes, least to most restrictive.
_ACCESS_ORDER: tuple[str, ...] = (
    "allow", "re_evaluate", "require_approval", "narrow", "revoke", "deny")
_RANK: dict[str, int] = {name: i for i, name in enumerate(_ACCESS_ORDER)}


def _rank(outcome: str) -> int:
    return _RANK.get(outcome, len(_ACCESS_ORDER))  # unknown -> most restrictive


def most_restrictive(outcomes: tuple[str, ...]) -> str:
    if not outcomes:
        return "deny"
    return max(outcomes, key=_rank)


# Map a receiver signal decision onto an access outcome.
_SIGNAL_TO_ACCESS: dict[str, str] = {
    "no_change": "allow",
    "re_evaluate": "re_evaluate",
    "narrow_future_permits": "narrow",
    "require_human_approval": "require_approval",
    "revoke_active_permits": "revoke",
    "suspend_passport": "revoke",
    "suspend_issuer": "deny",
}


@dataclass(frozen=True, slots=True)
class CompositionResult:
    final_access: str
    reason_codes: tuple[str, ...]
    inputs: dict[str, str]

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": "1.0",
            "final_access": self.final_access,
            "inputs": dict(self.inputs),
            "reason_codes": list(self.reason_codes),
            "label": "local_demo",
        }


def compose(
    *,
    authoritative_authz: str,
    signal_decision: str,
    signal_available: bool = True,
    identity_matches: bool = True,
) -> CompositionResult:
    """Compose the authoritative authz decision with the CodeTrials signal impact. Fails closed."""
    inputs: dict[str, str] = {
        "authoritative_authz": authoritative_authz,
        "signal_decision": signal_decision,
    }
    reason_codes: list[str] = []
    outcomes: list[str] = [authoritative_authz if authoritative_authz in _RANK else "deny"]

    if not identity_matches:
        # An identity/passport mismatch is authoritative-deny.
        reason_codes.append("SIGNAL_SUBJECT_MISMATCH")
        outcomes.append("deny")
    if not signal_available:
        # A missing signal cannot grant; it forces re-evaluation (fail closed).
        reason_codes.append("SIGNAL_STREAM_UNAVAILABLE")
        outcomes.append("re_evaluate")
    else:
        outcomes.append(_SIGNAL_TO_ACCESS.get(signal_decision, "re_evaluate"))

    final = most_restrictive(tuple(outcomes))
    if final in ("revoke", "deny") and not reason_codes:
        reason_codes.append("SIGNAL_POLICY_REVOKE")
    return CompositionResult(final, tuple(reason_codes) or ("SIGNAL_POLICY_NO_CHANGE",), inputs)


# --- A2A Agent Card binding -------------------------------------------------


def agent_card_hash(card: object) -> str:
    """Deterministic hash of a source-free A2A Agent Card summary (provider/version/skills/etc.)."""
    from codetrials.exchange.common import hash_obj

    return "sha256:" + hash_obj(card)


def agent_card_material_change(previous: dict[str, str], current: dict[str, str]) -> list[str]:
    """Return the source-free Agent Card fields that materially changed (bound by hash)."""
    watched = ("provider", "version", "skill", "security_scheme", "interface", "signing_key",
               "capability_category")
    return [f for f in watched if previous.get(f, "") != current.get(f, "")]
