"""Post-release outcome evaluator.

Decides whether a release outcome is healthy, degraded, unsafe, or unknown from the telemetry
summary (and, where present, the monitor pack's rollback triggers). Emits release reason codes
and whether a rollback is recommended or required. Public-safe: decision, reason codes, buckets.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import cast

OUTCOME_DECISIONS: tuple[str, ...] = (
    "release_outcome_healthy",
    "release_outcome_degraded",
    "release_outcome_unsafe",
    "release_outcome_unknown",
)

_BUCKET_RANK: dict[str, int] = {"low": 0, "medium": 1, "high": 2, "critical": 3, "unknown": 0}


@dataclass(frozen=True, slots=True)
class Outcome:
    outcome_id: str
    release_candidate_id: str
    decision: str
    reason_codes: tuple[str, ...]
    rollback_recommended: bool
    rollback_required: bool
    confidence: str
    created_at: str

    def to_dict(self) -> dict[str, object]:
        return {
            "outcome_id": self.outcome_id,
            "release_candidate_id": self.release_candidate_id,
            "decision": self.decision,
            "reason_codes": list(self.reason_codes),
            "rollback_recommended": self.rollback_recommended,
            "rollback_required": self.rollback_required,
            "confidence": self.confidence,
            "created_at": self.created_at,
        }


def _signals(telemetry: dict[str, object]) -> list[dict[str, object]]:
    return [cast("dict[str, object]", s)
            for s in cast("list[object]", telemetry.get("signals", []))]


def evaluate_outcome(
    telemetry: dict[str, object], *, candidate_id: str = "latest"
) -> Outcome:
    signals = _signals(telemetry)
    codes: list[str] = []
    rollback_required = False
    rollback_recommended = False

    if not signals:
        return Outcome(
            outcome_id=f"ctout_{hashlib.sha256(candidate_id.encode()).hexdigest()[:12]}",
            release_candidate_id=candidate_id,
            decision="release_outcome_unknown",
            reason_codes=(),
            rollback_recommended=False,
            rollback_required=False,
            confidence="low",
            created_at=datetime.now(UTC).isoformat(),
        )

    regressed: list[str] = []
    worst = 0
    for signal in signals:
        category = str(signal.get("category"))
        current = _BUCKET_RANK.get(str(signal.get("current_bucket")), 0)
        baseline = _BUCKET_RANK.get(str(signal.get("baseline_bucket")), 0)
        worst = max(worst, current)
        if current > baseline:
            regressed.append(category)
        if category == "security_validation_regression" and current >= 2:
            codes.append("POST_RELEASE_SECURITY_REGRESSION")
            rollback_required = True
        if category in ("error_rate", "payment_failure_rate") and current >= 3:
            codes.append("POST_RELEASE_ERROR_SPIKE")
            rollback_required = True

    codes = list(dict.fromkeys(codes))
    if rollback_required:
        decision = "release_outcome_unsafe"
    elif regressed and worst >= 2:
        decision = "release_outcome_degraded"
        rollback_recommended = True
    elif regressed:
        decision = "release_outcome_degraded"
    else:
        decision = "release_outcome_healthy"

    confidence = "high" if len(signals) >= 3 else "medium"
    seed = f"{candidate_id}:{decision}:{','.join(sorted(codes))}"
    return Outcome(
        outcome_id=f"ctout_{hashlib.sha256(seed.encode()).hexdigest()[:12]}",
        release_candidate_id=candidate_id,
        decision=decision,
        reason_codes=tuple(codes),
        rollback_recommended=rollback_recommended or rollback_required,
        rollback_required=rollback_required,
        confidence=confidence,
        created_at=datetime.now(UTC).isoformat(),
    )


def explain_outcome(outcome: Outcome) -> str:
    lines = [
        "# Post-release outcome",
        "",
        f"Decision: **{outcome.decision}** (confidence {outcome.confidence})",
        f"Rollback recommended: {outcome.rollback_recommended}",
        f"Rollback required: {outcome.rollback_required}",
        "",
        "## Reason codes",
    ]
    lines += [f"- {code}" for code in outcome.reason_codes] or ["- none"]
    lines.append("")
    return "\n".join(lines)
