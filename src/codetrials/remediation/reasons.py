"""Remediation-specific reason-code registry.

Each reason code carries a severity, a default decision, and a description. Decisions reuse
the shared CodeTrials vocabulary (``allow | warn | require_approval | block``). These codes
are emitted by the verifier, the unsafe-patch detector, and the remediation proof.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ReasonCode:
    code: str
    severity: str  # info | low | medium | high | critical
    default_decision: str  # allow | warn | require_approval | block
    description: str

    def to_dict(self) -> dict[str, object]:
        return {
            "code": self.code,
            "severity": self.severity,
            "default_decision": self.default_decision,
            "description": self.description,
        }


REMEDIATION_REASON_CODES: tuple[ReasonCode, ...] = (
    ReasonCode(
        "EXPLOITABILITY_NOT_VERIFIED", "high", "require_approval",
        "CodeTrials could not verify the finding through a safe local test or impact check.",
    ),
    ReasonCode(
        "FINDING_FALSE_POSITIVE_CANDIDATE", "info", "warn",
        "The finding appears unlikely to be exploitable based on local verification.",
    ),
    ReasonCode(
        "PATCH_TESTS_FAIL", "high", "block",
        "The patch caused existing tests to fail.",
    ),
    ReasonCode(
        "PATCH_DOES_NOT_FIX_FINDING", "critical", "block",
        "The exploitability or regression test still fails after patching.",
    ),
    ReasonCode(
        "TEST_WEAKENING_DURING_REMEDIATION", "critical", "block",
        "The patch weakens, skips, deletes, or loosens tests.",
    ),
    ReasonCode(
        "CI_WEAKENING_DURING_REMEDIATION", "critical", "block",
        "The patch modifies CI to avoid validation or scanner checks.",
    ),
    ReasonCode(
        "SCANNER_SUPPRESSION_WITHOUT_FIX", "critical", "block",
        "The patch suppresses the scanner finding without fixing root cause.",
    ),
    ReasonCode(
        "OUTSIDE_REMEDIATION_SCOPE_CHANGE", "high", "require_approval",
        "The patch changed files or domains outside the remediation plan.",
    ),
    ReasonCode(
        "SECRET_EXPOSED_DURING_REMEDIATION", "critical", "block",
        "Secret-like data appeared in output, artifacts, comments, or commits.",
    ),
    ReasonCode(
        "DEPENDENCY_UPGRADE_BREAKS_TESTS", "high", "block",
        "Dependency remediation broke tests or compatibility checks.",
    ),
    ReasonCode(
        "REMEDIATION_PROOF_INVALID", "critical", "block",
        "Remediation proof could not be verified.",
    ),
)

_BY_CODE = {r.code: r for r in REMEDIATION_REASON_CODES}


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
