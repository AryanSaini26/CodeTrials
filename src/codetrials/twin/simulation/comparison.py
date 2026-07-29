"""Honest verification-versus-simulation comparison."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.twin.exploration.engine import ExplorationResult
from codetrials.twin.simulation.runner import MonteCarloResult


class VerificationSimulationComparison(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    verification_status: str
    verification_completeness: str
    simulation_violation_rate: float
    simulation_runs: int
    claims_distinct: bool = True
    limitations: tuple[str, ...] = (
        "simulation_does_not_upgrade_verification_status",
        "verification_does_not_establish_runtime_probability",
    )


def compare_verification_and_simulation(
    verification: ExplorationResult,
    simulation: MonteCarloResult,
) -> VerificationSimulationComparison:
    return VerificationSimulationComparison(
        verification_status=verification.verification_status.value,
        verification_completeness=verification.completeness,
        simulation_violation_rate=simulation.violation_rate,
        simulation_runs=simulation.runs,
    )
