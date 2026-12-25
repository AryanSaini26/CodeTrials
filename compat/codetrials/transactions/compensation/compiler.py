"""Compile dependency-aware compensation plans from committed effects."""

from __future__ import annotations

from codetrials.transactions.compensation.ordering import compensation_order
from codetrials.transactions.compensation.schema import (
    CompensationContract,
    CompensationPlan,
)
from codetrials.transactions.plans.schema import TransactionPlan


def compile_compensation_plan(
    *,
    transaction_id: str,
    plan: TransactionPlan,
    plan_hash: str,
    committed_step_ids: set[str],
    contracts: list[CompensationContract],
) -> CompensationPlan:
    by_step = {contract.original_step_id: contract for contract in contracts}
    irreversible = sorted(
        step.step_id
        for step in plan.steps
        if step.step_id in committed_step_ids and step.effect_class == "irreversible"
    )
    missing = [
        step.step_id
        for step in plan.steps
        if step.step_id in committed_step_ids
        and step.effect_class in {"compensable", "reversible"}
        and step.step_id not in by_step
    ]
    selected = [
        by_step[step_id]
        for step_id in sorted(committed_step_ids)
        if step_id in by_step
    ]
    order = compensation_order(plan, selected)
    return CompensationPlan(
        transaction_id=transaction_id,
        plan_hash=plan_hash,
        contracts=selected,
        execution_order=order,
        irreversible_step_ids=irreversible,
        status=(
            "manual_recovery_required"
            if irreversible or missing
            else "ready"
        ),
    )
