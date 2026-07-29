"""Deterministic, source-free Operational Twin demonstration systems."""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.twin.counterexamples import (
    CounterexampleRecord,
    CounterexampleStep,
    MinimalityEvidence,
)
from codetrials.twin.exploration.engine import (
    ExplorationLimits,
    ExplorationResult,
    TransitionEdge,
    explore,
)
from codetrials.twin.exploration.state_hash import ExplorerState
from codetrials.twin.simulation.runner import MonteCarloResult, monte_carlo

CONCURRENT_SCENARIO = "concurrent-agents-violate-release-invariant"
RELEASE_ROLLBACK_SCENARIO = "concurrent-release-and-rollback"


@dataclass(frozen=True, slots=True)
class SafeReleaseSystem:
    """Small finite workflow that preserves the reviewed release invariant."""

    def initial_states(self) -> tuple[ExplorerState, ...]:
        return ({"release_state": "ready", "approval": True, "generation": 0},)

    def successors(self, state: ExplorerState) -> tuple[TransitionEdge, ...]:
        release_state = state["release_state"]
        raw_generation = state["generation"]
        if not isinstance(raw_generation, int) or isinstance(raw_generation, bool):
            raise ValueError("fixture release generation must be an integer")
        generation = raw_generation
        if release_state == "ready":
            return (
                TransitionEdge(
                    transition_id="deploy",
                    target_state={
                        "release_state": "deployed",
                        "approval": True,
                        "generation": generation + 1,
                    },
                    participant_category="release_agent",
                    resource_categories=("deployment_environment",),
                ),
            )
        if release_state == "deployed":
            return (
                TransitionEdge(
                    transition_id="complete",
                    target_state={
                        "release_state": "complete",
                        "approval": True,
                        "generation": generation,
                    },
                    participant_category="release_agent",
                    resource_categories=("deployment_environment",),
                ),
            )
        return ()

    def terminal(self, state: ExplorerState) -> bool:
        return state["release_state"] == "complete"


@dataclass(frozen=True, slots=True)
class ConcurrentReleaseSystem:
    """Fixture system with a deliberately unsafe concurrent rollback interleaving."""

    def initial_states(self) -> tuple[ExplorerState, ...]:
        return ({"release_state": "ready", "approval": True, "generation": 0},)

    def successors(self, state: ExplorerState) -> tuple[TransitionEdge, ...]:
        release_state = state["release_state"]
        raw_generation = state["generation"]
        if not isinstance(raw_generation, int) or isinstance(raw_generation, bool):
            raise ValueError("fixture release generation must be an integer")
        generation = raw_generation
        if release_state == "ready":
            return (
                TransitionEdge(
                    transition_id="deploy-agent-a",
                    target_state={
                        "release_state": "deployed",
                        "approval": True,
                        "generation": generation + 1,
                    },
                    participant_category="release_agent_a",
                    resource_categories=("deployment_environment",),
                ),
                TransitionEdge(
                    transition_id="rollback-agent-b",
                    target_state={
                        "release_state": "rollback_without_lease",
                        "approval": True,
                        "generation": generation + 1,
                    },
                    participant_category="release_agent_b",
                    resource_categories=("deployment_environment",),
                ),
            )
        return ()

    def terminal(self, state: ExplorerState) -> bool:
        return state["release_state"] in {"deployed", "rollback_without_lease"}


def release_invariants(state: ExplorerState) -> tuple[str, ...]:
    if state["release_state"] == "rollback_without_lease":
        return ("property-release-rollback-requires-lease",)
    return ()


def run_native_demo(*, unsafe: bool = False, bound: int = 25) -> ExplorationResult:
    system = ConcurrentReleaseSystem() if unsafe else SafeReleaseSystem()
    return explore(
        system,
        release_invariants,
        limits=ExplorationLimits(max_states=100, max_depth=bound),
    )


def run_release_simulation(*, runs: int, seed: int = 50) -> MonteCarloResult:
    system = ConcurrentReleaseSystem()
    return monte_carlo(
        system,
        initial_state=system.initial_states()[0],
        evaluate_properties=release_invariants,
        runs=runs,
        max_steps=5,
        seed=seed,
    )


def demo_counterexample() -> CounterexampleRecord:
    result = run_native_demo(unsafe=True)
    native = result.counterexample
    if native is None:
        raise RuntimeError("deterministic unsafe fixture did not produce a counterexample")
    return CounterexampleRecord(
        initial_state_hash=native.initial_state_hash,
        final_state_hash=native.final_state_hash,
        steps=tuple(
            CounterexampleStep(
                sequence=step.sequence,
                source_state_hash=step.source_state_hash,
                transition_id=step.transition_id,
                target_state_hash=step.target_state_hash,
                participant_category=step.participant_category,
                resource_categories=step.resource_categories,
                fault_category=step.fault_category,
            )
            for step in native.steps
        ),
        participant_categories=("release_agent_a", "release_agent_b"),
        resource_state_categories=("deployment_environment",),
        violated_property_id=native.violated_property_id,
        assumptions=("bounded_two_agent_interleaving",),
        bound=25,
        backend="native",
        minimality=MinimalityEvidence(
            status="shortest_by_bfs",
            replay_validated=True,
        ),
        limitations=native.limitations,
    )
