"""Deterministic scenarios and seeded Monte Carlo simulation."""

from __future__ import annotations

import random
from collections.abc import Callable
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field

from codetrials.twin.exploration.engine import TransitionEdge
from codetrials.twin.exploration.state_hash import ExplorerState, state_hash
from codetrials.twin.simulation.schema import Scenario, TransitionProbability

PropertyEvaluator = Callable[[ExplorerState], tuple[str, ...]]


class SimulationSystem(Protocol):
    def successors(self, state: ExplorerState) -> tuple[TransitionEdge, ...]: ...

    def terminal(self, state: ExplorerState) -> bool: ...


class SimulationStep(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    sequence: int
    transition_id: str
    source_state_hash: str
    target_state_hash: str
    active_fault_categories: tuple[str, ...]


class SimulationResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    result_type: Literal["simulation_observation"] = "simulation_observation"
    scenario_id: str
    status: Literal["completed", "schedule_blocked", "step_bound_reached"]
    steps: tuple[SimulationStep, ...]
    final_state_hash: str
    violated_property_ids: tuple[str, ...]
    transition_coverage: tuple[str, ...]
    proof_claim: Literal[False] = False
    limitations: tuple[str, ...] = ("simulation_is_not_proof",)


class MonteCarloResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    result_type: Literal["monte_carlo_estimate"] = "monte_carlo_estimate"
    runs: int = Field(ge=1)
    seed: int
    violation_runs: int
    violation_rate: float
    completed_runs: int
    transition_coverage: tuple[str, ...]
    proof_claim: Literal[False] = False
    limitations: tuple[str, ...] = (
        "sampled_estimate_only",
        "probabilities_are_simulation_inputs",
        "simulation_is_not_proof",
    )


def run_scenario(
    system: SimulationSystem,
    scenario: Scenario,
    evaluate_properties: PropertyEvaluator,
) -> SimulationResult:
    state = dict(scenario.initial_state)
    steps: list[SimulationStep] = []
    coverage: set[str] = set()
    schedule = list(scenario.scheduled_transition_ids)
    status: Literal["completed", "schedule_blocked", "step_bound_reached"] = "completed"
    for sequence in range(1, scenario.max_steps + 1):
        violations = evaluate_properties(state)
        if violations or system.terminal(state):
            break
        edges = tuple(sorted(system.successors(state), key=lambda item: item.transition_id))
        if not edges:
            break
        if schedule:
            selected_id = schedule.pop(0)
            selected = next((edge for edge in edges if edge.transition_id == selected_id), None)
            if selected is None:
                status = "schedule_blocked"
                break
        else:
            selected = edges[0]
        active_faults = tuple(
            sorted(
                fault.category.value
                for fault in scenario.faults
                if fault.inject_after_step <= sequence
                < fault.inject_after_step + fault.duration_steps
            )
        )
        source_hash = state_hash(state)
        state = dict(selected.target_state)
        coverage.add(selected.transition_id)
        steps.append(
            SimulationStep(
                sequence=sequence,
                transition_id=selected.transition_id,
                source_state_hash=source_hash,
                target_state_hash=state_hash(state),
                active_fault_categories=active_faults,
            )
        )
    else:
        status = "step_bound_reached"
    return SimulationResult(
        scenario_id=scenario.scenario_id,
        status=status,
        steps=tuple(steps),
        final_state_hash=state_hash(state),
        violated_property_ids=tuple(sorted(evaluate_properties(state))),
        transition_coverage=tuple(sorted(coverage)),
    )


def _weighted_choice(
    rng: random.Random,
    edges: tuple[TransitionEdge, ...],
    probabilities: dict[str, float],
) -> TransitionEdge:
    weights = [probabilities.get(edge.transition_id, 1.0) for edge in edges]
    return rng.choices(edges, weights=weights, k=1)[0]


def monte_carlo(
    system: SimulationSystem,
    *,
    initial_state: ExplorerState,
    evaluate_properties: PropertyEvaluator,
    runs: int,
    max_steps: int,
    seed: int,
    probabilities: tuple[TransitionProbability, ...] = (),
) -> MonteCarloResult:
    if runs < 1 or max_steps < 1:
        raise ValueError("Monte Carlo runs and max_steps must be positive")
    rng = random.Random(seed)
    weights = {item.transition_id: item.probability for item in probabilities}
    violations = 0
    completed = 0
    coverage: set[str] = set()
    for _ in range(runs):
        state = dict(initial_state)
        for _ in range(max_steps):
            if evaluate_properties(state):
                violations += 1
                break
            if system.terminal(state):
                completed += 1
                break
            edges = tuple(sorted(system.successors(state), key=lambda item: item.transition_id))
            if not edges:
                completed += 1
                break
            selected = _weighted_choice(rng, edges, weights)
            coverage.add(selected.transition_id)
            state = dict(selected.target_state)
        else:
            if evaluate_properties(state):
                violations += 1
    return MonteCarloResult(
        runs=runs,
        seed=seed,
        violation_runs=violations,
        violation_rate=violations / runs,
        completed_runs=completed,
        transition_coverage=tuple(sorted(coverage)),
    )
