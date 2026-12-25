"""Compensation ordering honors dependencies and explicit constraints."""

from __future__ import annotations

from codetrials.transactions.compensation.schema import CompensationContract
from codetrials.transactions.plans.schema import TransactionPlan


def compensation_order(
    plan: TransactionPlan,
    contracts: list[CompensationContract],
) -> list[str]:
    contract_steps = {contract.original_step_id for contract in contracts}
    dependencies: dict[str, set[str]] = {
        contract.original_step_id: set(contract.run_after_compensation_steps)
        & contract_steps
        for contract in contracts
    }
    # If original B depends on A, compensate A only after compensating B.
    for step in plan.steps:
        if step.step_id not in contract_steps:
            continue
        for original_dependency in step.dependencies:
            if original_dependency in contract_steps:
                dependencies[original_dependency].add(step.step_id)
    order: list[str] = []
    remaining = set(contract_steps)
    while remaining:
        ready = sorted(
            step_id for step_id in remaining if not (dependencies[step_id] & remaining)
        )
        if not ready:
            raise ValueError("compensation ordering constraints contain a cycle")
        order.extend(ready)
        remaining.difference_update(ready)
    return order
