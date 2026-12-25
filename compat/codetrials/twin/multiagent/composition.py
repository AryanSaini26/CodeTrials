"""Compose multiple frozen Transaction Plans without changing plan ownership."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.transactions.plans import FrozenTransactionPlan


class PlanStepReference(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    plan_hash: str
    plan_id: str
    step_id: str
    participant_id: str
    resource_hash: str
    effect_class: str
    dependencies: tuple[str, ...]


class ComposedPlanSet(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "1"
    plan_hashes: tuple[str, ...]
    steps: tuple[PlanStepReference, ...]
    shared_resource_hashes: tuple[str, ...]
    limitations: tuple[str, ...] = (
        "composition preserves each frozen plan and its internal dependencies",
        "cross-plan order is nondeterministic unless explicitly constrained",
    )


def compose_transaction_plans(
    artifacts: tuple[FrozenTransactionPlan, ...],
) -> ComposedPlanSet:
    ordered = tuple(sorted(artifacts, key=lambda item: item.plan_hash))
    steps = tuple(
        PlanStepReference(
            plan_hash=artifact.plan_hash,
            plan_id=artifact.plan.plan_id,
            step_id=step.step_id,
            participant_id=step.participant_id,
            resource_hash=step.resource_hash,
            effect_class=step.effect_class,
            dependencies=tuple(sorted(step.dependencies)),
        )
        for artifact in ordered
        for step in artifact.plan.steps
    )
    resource_counts: dict[str, set[str]] = {}
    for step in steps:
        resource_counts.setdefault(step.resource_hash, set()).add(step.plan_hash)
    return ComposedPlanSet(
        plan_hashes=tuple(item.plan_hash for item in ordered),
        steps=steps,
        shared_resource_hashes=tuple(
            sorted(
                resource
                for resource, plans in resource_counts.items()
                if len(plans) > 1
            )
        ),
    )
