"""Verify compensation outcomes against expected residual states."""

from __future__ import annotations

from codetrials.transactions.compensation.executor import CompensationExecution
from codetrials.transactions.compensation.schema import CompensationContract


def verify_compensation(
    contract: CompensationContract,
    execution: CompensationExecution,
    *,
    observed_residual_state: str,
) -> bool:
    return (
        execution.status == "compensated"
        and bool(execution.effect_hash)
        and observed_residual_state == contract.expected_residual_state
    )
