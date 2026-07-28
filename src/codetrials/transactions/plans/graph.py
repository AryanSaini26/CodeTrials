"""Fail-closed graph and semantic validation for Transaction Plan v1."""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.transactions.plans.schema import PlanStep, TransactionPlan

_EFFECT_CLASSES = frozenset({
    "read_only",
    "pure_computation",
    "idempotent_write",
    "conditionally_idempotent_write",
    "reservable",
    "prepare_commit",
    "compensable",
    "reversible",
    "irreversible",
    "human_only",
    "unknown",
})
_GUARANTEES = frozenset({
    "exactly_once_effect",
    "effectively_once",
    "at_least_once",
    "at_most_once",
    "compensable",
    "best_effort",
    "outcome_uncertain",
    "unsupported",
})
_WRITES = _EFFECT_CLASSES - {"read_only", "pure_computation", "human_only"}


@dataclass(frozen=True, slots=True)
class PlanValidation:
    valid: bool
    errors: tuple[str, ...]
    warnings: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": "4.9",
            "valid": self.valid,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
        }


def validate_plan(plan: TransactionPlan) -> PlanValidation:
    errors: list[str] = []
    warnings: list[str] = []
    by_id = {step.step_id: step for step in plan.steps}
    ids = [step.step_id for step in plan.steps]
    if not plan.steps:
        errors.append("plan has no steps")
    if len(ids) != len(set(ids)):
        errors.append("duplicate step ids")
    for step in plan.steps:
        errors.extend(_step_errors(step, by_id))
    try:
        order = topological_order(plan)
    except ValueError:
        errors.append("dependency cycle detected")
        order = []
    if order:
        errors.extend(_reachability_errors(plan, by_id))
        errors.extend(_conflict_errors(plan, by_id))
        errors.extend(_irreversible_order_errors(plan, by_id))
    for final_id in plan.final_step_ids:
        if final_id not in by_id:
            errors.append(f"unknown final step: {final_id}")
    if not plan.final_step_ids:
        errors.append("plan has no final step")
    if not plan.approval_boundaries and any(
        step.effect_class == "irreversible" for step in plan.steps
    ):
        errors.append("irreversible plan has no approval boundary")
    if any(step.requested_guarantee == "unsupported" for step in plan.steps):
        warnings.append("one or more steps explicitly report an unsupported guarantee")
    return PlanValidation(not errors, tuple(sorted(set(errors))), tuple(sorted(set(warnings))))


def topological_order(plan: TransactionPlan) -> list[str]:
    ids = {step.step_id for step in plan.steps}
    indegree = dict.fromkeys(ids, 0)
    adjacency: dict[str, list[str]] = {step_id: [] for step_id in ids}
    for step in plan.steps:
        for dependency in step.dependencies:
            if dependency in ids:
                adjacency[dependency].append(step.step_id)
                indegree[step.step_id] += 1
    queue = sorted(step_id for step_id, degree in indegree.items() if degree == 0)
    result: list[str] = []
    while queue:
        current = queue.pop(0)
        result.append(current)
        for child in sorted(adjacency[current]):
            indegree[child] -= 1
            if indegree[child] == 0:
                queue.append(child)
                queue.sort()
    if len(result) != len(ids):
        raise ValueError("plan graph contains a cycle")
    return result


def _step_errors(step: PlanStep, by_id: dict[str, PlanStep]) -> list[str]:
    errors: list[str] = []
    for dependency in step.dependencies:
        if dependency not in by_id:
            errors.append(f"missing dependency {dependency} for {step.step_id}")
        if dependency == step.step_id:
            errors.append(f"step {step.step_id} depends on itself")
    if step.effect_class not in _EFFECT_CLASSES:
        errors.append(f"unsupported effect class for {step.step_id}")
    if step.requested_guarantee not in _GUARANTEES:
        errors.append(f"unsupported guarantee for {step.step_id}")
    if step.effect_class in {"compensable", "reversible"} and not step.compensation_operation:
        errors.append(f"missing compensation for {step.step_id}")
    if step.effect_class == "irreversible" and not step.approval_required:
        errors.append(f"missing approval boundary for irreversible step {step.step_id}")
    if step.retry.max_attempts > 1 and step.effect_class in {"irreversible", "unknown"}:
        errors.append(f"unsafe retry policy for {step.step_id}")
    if step.requested_guarantee == "exactly_once_effect" and step.effect_class not in {
        "idempotent_write",
        "conditionally_idempotent_write",
        "prepare_commit",
    }:
        errors.append(f"exactly-once guarantee lacks supporting primitive for {step.step_id}")
    return errors


def _ancestors(step_id: str, by_id: dict[str, PlanStep]) -> set[str]:
    result: set[str] = set()
    stack = list(by_id[step_id].dependencies)
    while stack:
        current = stack.pop()
        if current in result or current not in by_id:
            continue
        result.add(current)
        stack.extend(by_id[current].dependencies)
    return result


def _reachability_errors(
    plan: TransactionPlan, by_id: dict[str, PlanStep]
) -> list[str]:
    contributing = set(plan.final_step_ids)
    for final_id in plan.final_step_ids:
        if final_id in by_id:
            contributing.update(_ancestors(final_id, by_id))
    return [
        f"step {step.step_id} is unreachable from the final state"
        for step in plan.steps
        if step.step_id not in contributing
    ]


def _conflict_errors(
    plan: TransactionPlan, by_id: dict[str, PlanStep]
) -> list[str]:
    errors: list[str] = []
    for index, left in enumerate(plan.steps):
        if left.effect_class not in _WRITES:
            continue
        for right in plan.steps[index + 1:]:
            if right.effect_class not in _WRITES or left.resource_hash != right.resource_hash:
                continue
            left_before = left.step_id in _ancestors(right.step_id, by_id)
            right_before = right.step_id in _ancestors(left.step_id, by_id)
            if not left_before and not right_before:
                errors.append(
                    f"conflicting unordered resource writes: {left.step_id}, {right.step_id}"
                )
    return errors


def _irreversible_order_errors(
    plan: TransactionPlan, by_id: dict[str, PlanStep]
) -> list[str]:
    errors: list[str] = []
    for irreversible in (
        step for step in plan.steps if step.effect_class == "irreversible"
    ):
        for candidate in plan.steps:
            if (
                irreversible.step_id in _ancestors(candidate.step_id, by_id)
                and candidate.effect_class in _WRITES
            ):
                errors.append(
                    f"irreversible step {irreversible.step_id} is not ordered last"
                )
    return errors
