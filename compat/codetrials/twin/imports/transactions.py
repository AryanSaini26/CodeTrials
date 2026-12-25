"""Frozen v4.9 Transaction Plan import."""

from __future__ import annotations

from codetrials.exchange.common import hash_obj
from codetrials.transactions.plans import FrozenTransactionPlan
from codetrials.twin.imports.models import DraftTransition, ModelImportDraft


def import_frozen_transaction(artifact: FrozenTransactionPlan) -> ModelImportDraft:
    if artifact.plan.status != "frozen":
        raise ValueError("Transaction Plan import requires a frozen plan")
    if artifact.plan_hash != hash_obj(artifact.plan.model_dump(mode="json")):
        raise ValueError("frozen Transaction Plan hash mismatch")
    transitions = tuple(
        DraftTransition(
            transition_category=f"plan_step_{index}",
            participant_category="participant-" + hash_obj(step.participant_id)[:16],
            resource_category=step.resource_category,
            effect_category=step.effect_class,
            precondition_categories=tuple(
                sorted({
                    "resource_precondition" if step.precondition_ids else "",
                    "reservation" if step.reservation_required else "",
                    "approval" if step.approval_required else "",
                    "bounded_retry" if step.retry.max_attempts > 1 else "",
                } - {""})
            ),
            limitation_categories=(
                ("unknown_outcome_retry_blocked",)
                if step.retry.retry_after_unknown_outcome is False
                else ()
            ),
        )
        for index, step in enumerate(artifact.plan.steps)
    )
    constraints: set[str] = set()
    for step in artifact.plan.steps:
        if step.precondition_ids:
            constraints.add("resource_preconditions")
        if step.reservation_required:
            constraints.add("reservations")
        if step.approval_required:
            constraints.add("approval_boundaries")
        if step.dependencies:
            constraints.add("dependency_ordering")
    return ModelImportDraft(
        import_type="transaction",
        artifact_hash=artifact.plan_hash,
        participant_categories=tuple(
            sorted("participant-" + hash_obj(item)[:16] for item in artifact.plan.participant_ids)
        ),
        resource_categories=tuple(
            sorted({step.resource_category for step in artifact.plan.steps})
        ),
        transitions=transitions,
        constraints=tuple(sorted(constraints)),
        limitations=tuple(
            sorted(set(artifact.plan.limitations) | {"requires_participant_contract_import"})
        ),
    )
