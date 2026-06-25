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
}


def reason(code: str) -> Reason:
    return REASONS[code]
