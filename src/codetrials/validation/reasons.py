"""AppSec validation reason-code registry.

Each reason code carries a severity and a default decision (shared CodeTrials vocabulary:
``allow | warn | require_approval | block``). These codes are emitted by the validators, the
exploit-path graph, and the validation proof.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ReasonCode:
    code: str
    severity: str
    default_decision: str
    description: str

    def to_dict(self) -> dict[str, object]:
        return {
            "code": self.code, "severity": self.severity,
            "default_decision": self.default_decision, "description": self.description,
        }


VALIDATION_REASON_CODES: tuple[ReasonCode, ...] = (
    ReasonCode("VALIDATED_EXPLOIT_PATH", "critical", "block",
               "CodeTrials safely reproduced a path from entry point to vulnerable behavior."),
    ReasonCode("EXPLOITABILITY_NOT_REPRODUCED", "info", "warn",
               "CodeTrials could not reproduce the finding in the local validation twin."),
    ReasonCode("AUTH_BYPASS_VALIDATED", "critical", "block",
               "CodeTrials validated unauthorized access to a protected route or object."),
    ReasonCode("IDOR_VALIDATED", "critical", "block",
               "CodeTrials validated access to another user's object via missing authorization."),
    ReasonCode("SSRF_EGRESS_VALIDATED", "high", "block",
               "CodeTrials validated an unsafe outbound request path using a safe local mock."),
    ReasonCode("PATH_TRAVERSAL_VALIDATED", "high", "block",
               "CodeTrials validated unsafe file path handling using a safe local fixture."),
    ReasonCode("XSS_VALIDATED", "high", "block",
               "CodeTrials validated unsafe output rendering in a local fixture."),
    ReasonCode("INJECTION_VALIDATED", "critical", "block",
               "CodeTrials validated unsafe input reaching an interpreter or query boundary."),
    ReasonCode("DEPENDENCY_REACHABLE", "high", "require_approval",
               "A vulnerable dependency appears reachable from application code."),
    ReasonCode("VALIDATION_PROOF_INVALID", "critical", "block",
               "Validation proof failed verification."),
    ReasonCode("REGRESSION_PACK_FAILED", "critical", "block",
               "A previously verified security regression test failed."),
)

_BY_CODE = {r.code: r for r in VALIDATION_REASON_CODES}


def reason(code: str) -> ReasonCode | None:
    return _BY_CODE.get(code)


def is_reason(code: str) -> bool:
    return code in _BY_CODE


def worst_decision(codes: tuple[str, ...]) -> str:
    rank = {"allow": 0, "warn": 1, "stage": 2, "require_approval": 3, "block": 4}
    decisions = [_BY_CODE[c].default_decision for c in codes if c in _BY_CODE]
    if not decisions:
        return "allow"
    return max(decisions, key=lambda d: rank.get(d, 0))
