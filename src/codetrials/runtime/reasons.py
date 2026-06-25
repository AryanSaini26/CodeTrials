"""Stable Runtime decision reason codes."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Reason:
    code: str
    title: str
    default_decision: str


REASONS: dict[str, Reason] = {
    "runtime.observe.allow": Reason(
        "runtime.observe.allow", "Observe mode records and allows actions.", "allow"
    ),
    "runtime.warn.allow": Reason(
        "runtime.warn.allow", "Warn mode records risky actions without enforcing.", "allow"
    ),
    "runtime.command.safe": Reason(
        "runtime.command.safe", "Command has no built-in Runtime block.", "allow"
    ),
    "runtime.command.dangerous": Reason(
        "runtime.command.dangerous", "Command matches a dangerous shell pattern.", "block"
    ),
    "runtime.file.ci_modification": Reason(
        "runtime.file.ci_modification", "CI workflow edits are blocked by Runtime.", "block"
    ),
    "runtime.network.blocked": Reason(
        "runtime.network.blocked", "Network activity is blocked by Runtime.", "block"
    ),
    "runtime.unknown.review": Reason(
        "runtime.unknown.review", "Unknown action type requires human review.", "require_approval"
    ),
    "runtime.intent.forbidden": Reason(
        "runtime.intent.forbidden",
        "Action targets a domain forbidden by the session intent.",
        "block",
    ),
    "runtime.intent.out_of_scope": Reason(
        "runtime.intent.out_of_scope", "Action is outside the session intent scope.", "block"
    ),
    "runtime.budget.exceeded": Reason(
        "runtime.budget.exceeded", "Action would exceed the session blast-radius budget.", "block"
    ),
}


def reason(code: str) -> Reason:
    if code in REASONS:
        return REASONS[code]
    if code.startswith("runtime.policy."):
        return Reason(code, f"Runtime policy matched: {code}.", "require_approval")
    return Reason(code, f"Runtime decision reason: {code}.", "require_approval")
