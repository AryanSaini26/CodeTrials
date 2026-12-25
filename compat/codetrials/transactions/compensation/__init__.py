"""Dependency-aware saga compensation and manual recovery."""

from codetrials.transactions.compensation.compiler import compile_compensation_plan
from codetrials.transactions.compensation.executor import (
    CompensationExecution,
    FixtureCompensationParticipant,
    execute_compensation,
)
from codetrials.transactions.compensation.schema import (
    CompensationContract,
    CompensationPlan,
)

__all__ = [
    "CompensationContract",
    "CompensationExecution",
    "CompensationPlan",
    "FixtureCompensationParticipant",
    "compile_compensation_plan",
    "execute_compensation",
]
