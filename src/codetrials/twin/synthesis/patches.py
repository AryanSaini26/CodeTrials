"""Transaction Plan patch preview and property-preservation recheck."""

from __future__ import annotations

from collections.abc import Callable

from pydantic import BaseModel, ConfigDict

from codetrials.transactions.plans import (
    FrozenTransactionPlan,
    PlanStep,
    TransactionPlan,
)
from codetrials.twin.synthesis.guards import GuardKind, GuardSuggestionSet


class PatchOperation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    operation: str
    path: str
    value: object
    reason: str


class PlanPatchPreview(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "1"
    source_plan_hash: str
    operations: tuple[PatchOperation, ...]
    proposed_plan: TransactionPlan
    applied: bool = False
    review_status: str = "review_required"
    approval_invalidated: bool = True
    limitations: tuple[str, ...] = (
        "preview never mutates or freezes the source plan",
        "authorized review and property recheck are required",
    )


class PropertyPreservationResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: str
    preserved_property_ids: tuple[str, ...]
    violated_property_ids: tuple[str, ...]
    verification_backend: str
    limitations: tuple[str, ...]


def preview_transaction_plan_patch(
    artifact: FrozenTransactionPlan,
    guards: GuardSuggestionSet,
) -> PlanPatchPreview:
    operations: list[PatchOperation] = []
    target_ids = {
        target
        for suggestion in guards.suggestions
        for target in suggestion.target_transition_ids
    }
    steps: list[PlanStep] = []
    for index, step in enumerate(artifact.plan.steps):
        if step.step_id not in target_ids:
            steps.append(step)
            continue
        kinds = {
            suggestion.kind
            for suggestion in guards.suggestions
            if step.step_id in suggestion.target_transition_ids
        }
        updates: dict[str, object] = {}
        if GuardKind.ADD_PRECONDITION in kinds:
            preconditions = sorted({
                *step.precondition_ids,
                f"guard-{guards.counterexample_property_id}",
            })
            updates["precondition_ids"] = preconditions
            operations.append(
                PatchOperation(
                    operation="replace",
                    path=f"/steps/{index}/precondition_ids",
                    value=preconditions,
                    reason="review-required synthesized precondition",
                )
            )
        if GuardKind.ADD_RESERVATION in kinds:
            updates["reservation_required"] = True
            operations.append(
                PatchOperation(
                    operation="replace",
                    path=f"/steps/{index}/reservation_required",
                    value=True,
                    reason="review-required synthesized reservation",
                )
            )
        if GuardKind.ADD_APPROVAL_BOUNDARY in kinds:
            updates["approval_required"] = True
            operations.append(
                PatchOperation(
                    operation="replace",
                    path=f"/steps/{index}/approval_required",
                    value=True,
                    reason="review-required synthesized approval boundary",
                )
            )
        if GuardKind.REDUCE_RETRY_COUNT in kinds:
            updates["retry"] = step.retry.model_copy(update={"max_attempts": 1})
            operations.append(
                PatchOperation(
                    operation="replace",
                    path=f"/steps/{index}/retry/max_attempts",
                    value=1,
                    reason="review-required retry reduction",
                )
            )
        steps.append(step.model_copy(update=updates))
    proposed = artifact.plan.model_copy(
        update={
            "steps": steps,
            "status": "draft",
            "plan_version": artifact.plan.plan_version + 1,
            "supersedes_plan_hash": artifact.plan_hash,
        }
    )
    return PlanPatchPreview(
        source_plan_hash=artifact.plan_hash,
        operations=tuple(operations),
        proposed_plan=proposed,
    )


PropertyRecheck = Callable[[TransactionPlan], tuple[str, ...]]


def recheck_property_preservation(
    preview: PlanPatchPreview,
    property_ids: tuple[str, ...],
    evaluate: PropertyRecheck,
    *,
    backend: str,
) -> PropertyPreservationResult:
    violations = tuple(sorted(set(evaluate(preview.proposed_plan))))
    declared = set(property_ids)
    unexpected = tuple(sorted(set(violations) - declared))
    preserved = tuple(sorted(declared - set(violations)))
    status = "passed" if not violations and not unexpected else "failed"
    return PropertyPreservationResult(
        status=status,
        preserved_property_ids=preserved,
        violated_property_ids=violations,
        verification_backend=backend,
        limitations=("recheck applies only to the declared model, properties, and bounds",),
    )
