"""Rollback plan generator.

Generates a safe, public-safe rollback *plan* — it never executes a rollback. The rollback type
is chosen from the change's capabilities (feature flag, rollback availability); actual mutation
always requires explicit confirmation. Steps are described as categories, not raw commands
against production systems.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import cast

ROLLBACK_TYPES: tuple[str, ...] = (
    "revert_pr", "redeploy_previous", "disable_feature_flag", "manual",
)


@dataclass(frozen=True, slots=True)
class RollbackPlan:
    rollback_plan_id: str
    release_candidate_id: str
    trigger_reason_codes: tuple[str, ...]
    rollback_type: str
    requires_confirmation: bool
    steps: tuple[str, ...]
    evidence_hashes: dict[str, str]
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "rollback_plan_id": self.rollback_plan_id,
            "release_candidate_id": self.release_candidate_id,
            "trigger_reason_codes": list(self.trigger_reason_codes),
            "rollback_type": self.rollback_type,
            "requires_confirmation": self.requires_confirmation,
            "steps": list(self.steps),
            "evidence_hashes": dict(self.evidence_hashes),
            "limitations": list(self.limitations),
        }


def plan_from_dict(item: dict[str, object]) -> RollbackPlan:
    def _tuple(key: str) -> tuple[str, ...]:
        value = item.get(key, [])
        return tuple(str(v) for v in cast("list[object]", value)) if isinstance(value, list) \
            else ()

    hashes = item.get("evidence_hashes", {})
    return RollbackPlan(
        rollback_plan_id=str(item.get("rollback_plan_id", "")),
        release_candidate_id=str(item.get("release_candidate_id", "")),
        trigger_reason_codes=_tuple("trigger_reason_codes"),
        rollback_type=str(item.get("rollback_type", "manual")),
        requires_confirmation=bool(item.get("requires_confirmation", True)),
        steps=_tuple("steps"),
        evidence_hashes={str(k): str(v) for k, v in cast("dict[str, object]", hashes).items()}
        if isinstance(hashes, dict) else {},
        limitations=_tuple("limitations"),
    )


def _steps_for(rollback_type: str) -> tuple[str, ...]:
    if rollback_type == "disable_feature_flag":
        return (
            "disable the feature flag for the changed capability",
            "confirm error/latency buckets return to baseline",
        )
    if rollback_type == "revert_pr":
        return (
            "open a revert of the release PR",
            "run the release gate on the revert",
            "confirm outcome telemetry returns to baseline",
        )
    if rollback_type == "redeploy_previous":
        return (
            "redeploy the previous known-good build",
            "confirm outcome telemetry returns to baseline",
        )
    return (
        "engage the service owner for a manual rollback decision",
        "capture the manual steps taken for the audit record",
    )


def build_rollback_plan(
    candidate: dict[str, object], header: dict[str, object], outcome: dict[str, object]
) -> RollbackPlan:
    trigger_codes = tuple(str(c) for c in cast("list[object]",
                                               outcome.get("reason_codes", [])))
    if bool(header.get("feature_flag")):
        rollback_type = "disable_feature_flag"
    elif bool(header.get("rollback_available")):
        rollback_type = "revert_pr"
    else:
        rollback_type = "manual"

    candidate_id = str(candidate.get("release_candidate_id", ""))
    evidence_hashes = {
        "release_candidate": str(candidate.get("evidence_context_hash", "")),
    }
    seed = f"{candidate_id}:{rollback_type}:{','.join(sorted(trigger_codes))}"
    return RollbackPlan(
        rollback_plan_id=f"ctrollback_{hashlib.sha256(seed.encode()).hexdigest()[:12]}",
        release_candidate_id=candidate_id,
        trigger_reason_codes=trigger_codes,
        rollback_type=rollback_type,
        requires_confirmation=True,
        steps=_steps_for(rollback_type),
        evidence_hashes={k: v for k, v in evidence_hashes.items() if v},
        limitations=(
            "This is a plan only; CodeTrials never executes a rollback automatically.",
            "Actual mutation requires explicit operator confirmation.",
        ),
    )


def validate_rollback_plan(plan: RollbackPlan) -> list[str]:
    problems: list[str] = []
    if plan.rollback_type not in ROLLBACK_TYPES:
        problems.append(f"invalid rollback_type: {plan.rollback_type}")
    if not plan.requires_confirmation:
        problems.append("rollback plan must require confirmation")
    if not plan.steps:
        problems.append("rollback plan has no steps")
    if not plan.rollback_plan_id.startswith("ctrollback_"):
        problems.append("invalid rollback_plan_id")
    return problems


def explain_rollback_plan(plan: RollbackPlan) -> str:
    lines = [
        "# Rollback plan",
        "",
        f"Type: **{plan.rollback_type}** (requires confirmation: {plan.requires_confirmation})",
        f"Triggers: {', '.join(plan.trigger_reason_codes) or 'none'}",
        "",
        "## Steps",
    ]
    lines += [f"{i + 1}. {step}" for i, step in enumerate(plan.steps)]
    lines.append("")
    lines.append("_CodeTrials never executes a rollback automatically._")
    lines.append("")
    return "\n".join(lines)
