"""Commit ordering with dependency, safe-parallel, irreversible-last, and approval barriers."""

from __future__ import annotations

from codetrials.transactions.plans.graph import topological_order
from codetrials.transactions.plans.schema import TransactionPlan


def commit_batches(plan: TransactionPlan) -> tuple[tuple[str, ...], ...]:
    by_id = {step.step_id: step for step in plan.steps}
    order = topological_order(plan)
    levels: dict[str, int] = {}
    for step_id in order:
        dependencies = by_id[step_id].dependencies
        levels[step_id] = 0 if not dependencies else 1 + max(
            levels[dependency] for dependency in dependencies
        )
    batches: list[tuple[str, ...]] = []
    for level in sorted(set(levels.values())):
        safe = sorted(
            step_id
            for step_id, step_level in levels.items()
            if step_level == level
            and by_id[step_id].effect_class != "irreversible"
            and not by_id[step_id].approval_required
        )
        barriers = sorted(
            step_id
            for step_id, step_level in levels.items()
            if step_level == level
            and (
                by_id[step_id].effect_class == "irreversible"
                or by_id[step_id].approval_required
            )
        )
        if safe:
            batches.append(tuple(safe))
        batches.extend((step_id,) for step_id in barriers)
    return tuple(batches)
