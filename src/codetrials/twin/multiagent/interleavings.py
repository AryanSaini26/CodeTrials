"""Bounded deterministic multi-agent interleaving exploration."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from codetrials.twin.multiagent.composition import ComposedPlanSet


class InterleavingResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schedules: tuple[tuple[str, ...], ...]
    schedules_explored: int = Field(ge=0)
    complete_within_bound: bool
    truncated: bool
    max_schedules: int = Field(ge=1)
    limitations: tuple[str, ...] = (
        "interleavings preserve per-plan order only",
        "result is bounded by max_schedules",
    )


def explore_interleavings(
    composition: ComposedPlanSet,
    *,
    max_schedules: int = 1_000,
) -> InterleavingResult:
    per_plan: dict[str, list[str]] = {
        plan_hash: [] for plan_hash in composition.plan_hashes
    }
    for step in composition.steps:
        per_plan[step.plan_hash].append(f"{step.plan_hash}:{step.step_id}")
    plan_ids = tuple(sorted(per_plan))
    schedules: list[tuple[str, ...]] = []
    truncated = False

    def visit(indices: tuple[int, ...], prefix: tuple[str, ...]) -> None:
        nonlocal truncated
        if len(schedules) >= max_schedules:
            truncated = True
            return
        if all(indices[index] == len(per_plan[plan]) for index, plan in enumerate(plan_ids)):
            schedules.append(prefix)
            return
        for index, plan in enumerate(plan_ids):
            position = indices[index]
            if position >= len(per_plan[plan]):
                continue
            next_indices = list(indices)
            next_indices[index] += 1
            visit(tuple(next_indices), (*prefix, per_plan[plan][position]))
            if truncated:
                return

    visit(tuple(0 for _ in plan_ids), ())
    return InterleavingResult(
        schedules=tuple(schedules),
        schedules_explored=len(schedules),
        complete_within_bound=not truncated,
        truncated=truncated,
        max_schedules=max_schedules,
    )
