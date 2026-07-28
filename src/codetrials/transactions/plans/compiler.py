"""Deterministic, authority-preserving Transaction Plan compiler."""

from __future__ import annotations

from codetrials.exchange.common import hash_obj, make_id
from codetrials.transactions.intents.schema import TransactionIntent
from codetrials.transactions.intents.validation import validate_intent
from codetrials.transactions.plans.schema import PlanStep, TransactionPlan


def compile_plan(
    intent: TransactionIntent,
    steps: list[PlanStep],
    *,
    expected_final_state: str,
    final_step_ids: list[str] | None = None,
) -> TransactionPlan:
    validation = validate_intent(intent)
    if not validation.valid:
        raise ValueError("cannot compile an invalid Transaction Intent")
    allowed_capabilities = set(intent.authority.capability_categories)
    allowed_resources = set(intent.authority.resource_categories)
    if len(steps) > intent.budget_constraints.max_steps:
        raise ValueError("plan exceeds intent step budget")
    mutation_count = sum(
        step.effect_class not in {"read_only", "pure_computation"} for step in steps
    )
    if mutation_count > intent.budget_constraints.max_mutations:
        raise ValueError("plan exceeds intent mutation budget")
    for step in steps:
        if step.operation_category not in allowed_capabilities:
            raise ValueError(f"step {step.step_id} invents authority")
        if step.resource_category not in allowed_resources:
            raise ValueError(f"step {step.step_id} exceeds resource authority")
    intent_hash = hash_obj(intent.model_dump(mode="json"))
    ordered = sorted(steps, key=lambda item: item.step_id)
    final_ids = sorted(final_step_ids or ([ordered[-1].step_id] if ordered else []))
    seed = {
        "intent_hash": intent_hash,
        "steps": [step.model_dump(mode="json") for step in ordered],
        "expected_final_state": expected_final_state,
        "final_step_ids": final_ids,
    }
    return TransactionPlan(
        plan_id=make_id("transaction-plan", [seed]),
        intent_hash=intent_hash,
        authority_hash=intent.authority.authority_hash,
        passport_hash=intent.authority.passport_hash,
        steps=ordered,
        participant_ids=sorted({step.participant_id for step in ordered}),
        precondition_ids=sorted({
            precondition for step in ordered for precondition in step.precondition_ids
        }),
        approval_boundaries=sorted({
            step.step_id for step in ordered if step.approval_required
        }),
        final_step_ids=final_ids,
        expected_final_state=expected_final_state,
        limitations=sorted(set(intent.limitations)),
    )
