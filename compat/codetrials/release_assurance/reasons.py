"""Release-assurance reason-code registry and decision states.

Reason codes carry a severity and a default release decision (one of the release decision
states below). They are emitted by the gate, the outcome evaluator, and the release
attestation. Public-safe: codes and descriptions only.
"""

from __future__ import annotations

from dataclasses import dataclass

# Release decision states (gate + outcome).
RELEASE_DECISIONS: tuple[str, ...] = (
    "release_allowed",
    "release_allowed_with_monitoring",
    "release_requires_approval",
    "release_hold",
    "release_blocked",
    "release_rollback_recommended",
    "release_rollback_required",
    "release_outcome_healthy",
    "release_outcome_degraded",
    "release_outcome_unsafe",
    "release_outcome_unknown",
)

# Ordering for worst-decision selection (higher = more restrictive).
_DECISION_RANK: dict[str, int] = {
    "release_allowed": 0,
    "release_outcome_healthy": 0,
    "release_allowed_with_monitoring": 1,
    "release_outcome_degraded": 2,
    "release_requires_approval": 3,
    "release_hold": 4,
    "release_outcome_unsafe": 4,
    "release_rollback_recommended": 5,
    "release_blocked": 6,
    "release_rollback_required": 7,
}


@dataclass(frozen=True, slots=True)
class ReleaseReasonCode:
    code: str
    severity: str
    default_decision: str
    description: str

    def to_dict(self) -> dict[str, object]:
        return {
            "code": self.code, "severity": self.severity,
            "default_decision": self.default_decision, "description": self.description,
        }


RELEASE_REASON_CODES: tuple[ReleaseReasonCode, ...] = (
    ReleaseReasonCode("MISSING_ACV_EVIDENCE", "critical", "release_blocked",
                      "Release is missing required Agent Change Verification evidence."),
    ReleaseReasonCode("MISSING_VALIDATION_PROOF", "high", "release_requires_approval",
                      "Release lacks validation proof for a sensitive change."),
    ReleaseReasonCode("HIGH_BLAST_RADIUS_AI_CHANGE", "high", "release_requires_approval",
                      "AI-generated change affects high-blast-radius areas."),
    ReleaseReasonCode("PAYMENT_ROUTE_CHANGED", "high", "release_requires_approval",
                      "Release modifies payment-related routes or logic."),
    ReleaseReasonCode("AUTH_ROUTE_CHANGED", "high", "release_requires_approval",
                      "Release modifies authentication or authorization surface."),
    ReleaseReasonCode("MONITOR_PACK_MISSING", "high", "release_blocked",
                      "Required post-release monitors are missing."),
    ReleaseReasonCode("CANARY_REQUIRED", "medium", "release_allowed_with_monitoring",
                      "Release requires staged rollout or canary monitoring."),
    ReleaseReasonCode("POST_RELEASE_ERROR_SPIKE", "critical", "release_rollback_required",
                      "Post-release telemetry shows error-rate spike."),
    ReleaseReasonCode("POST_RELEASE_SECURITY_REGRESSION", "critical", "release_rollback_required",
                      "Post-release validation indicates a security regression."),
    ReleaseReasonCode("ROLLBACK_PLAN_MISSING", "high", "release_blocked",
                      "High-risk release lacks a rollback plan."),
    ReleaseReasonCode("RELEASE_ATTESTATION_INVALID", "critical", "release_blocked",
                      "Release attestation failed verification."),
)

_BY_CODE = {r.code: r for r in RELEASE_REASON_CODES}


def reason(code: str) -> ReleaseReasonCode | None:
    return _BY_CODE.get(code)


def is_reason(code: str) -> bool:
    return code in _BY_CODE


def worst_decision(codes: tuple[str, ...]) -> str:
    decisions = [_BY_CODE[c].default_decision for c in codes if c in _BY_CODE]
    if not decisions:
        return "release_allowed"
    return max(decisions, key=lambda d: _DECISION_RANK.get(d, 0))
