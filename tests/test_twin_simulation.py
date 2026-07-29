from __future__ import annotations

from codetrials.twin.exploration.bfs import breadth_first
from codetrials.twin.exploration.engine import TransitionEdge
from codetrials.twin.exploration.state_hash import ExplorerState
from codetrials.twin.faults.catalog import FAULT_CATALOG
from codetrials.twin.faults.schema import Fault, FaultCategory
from codetrials.twin.simulation.comparison import compare_verification_and_simulation
from codetrials.twin.simulation.generator import (
    coverage_guided_scenarios,
    derived_scenario_drafts,
)
from codetrials.twin.simulation.runner import monte_carlo, run_scenario
from codetrials.twin.simulation.schema import Scenario, TransitionProbability


class BranchingSystem:
    def initial_states(self) -> tuple[ExplorerState, ...]:
        return ({"status": "start"},)

    def successors(self, state: ExplorerState) -> tuple[TransitionEdge, ...]:
        if state["status"] == "start":
            return (
                TransitionEdge(
                    transition_id="safe",
                    target_state={"status": "done"},
                ),
                TransitionEdge(
                    transition_id="unsafe",
                    target_state={"status": "violation"},
                ),
            )
        return ()

    def terminal(self, state: ExplorerState) -> bool:
        return state["status"] in {"done", "violation"}


def properties(state: ExplorerState) -> tuple[str, ...]:
    return ("property-safe",) if state["status"] == "violation" else ()


def test_fault_catalog_and_deterministic_scenario_observation() -> None:
    assert set(FAULT_CATALOG) == set(FaultCategory)
    scenario = Scenario(
        scenario_id="unsafe-schedule",
        scenario_category="concurrent_release",
        initial_state={"status": "start"},
        scheduled_transition_ids=("unsafe",),
        faults=(
            Fault(
                fault_id="stale-observation",
                category=FaultCategory.STALE_READ,
                inject_after_step=1,
            ),
        ),
        review_status="reviewed",
    )
    result = run_scenario(BranchingSystem(), scenario, properties)
    assert result.violated_property_ids == ("property-safe",)
    assert result.steps[0].active_fault_categories == ("stale_read",)
    assert result.proof_claim is False


def test_seeded_monte_carlo_is_repeatable_and_never_proof() -> None:
    probabilities = (
        TransitionProbability(transition_id="safe", probability=0.8),
        TransitionProbability(transition_id="unsafe", probability=0.2),
    )
    first = monte_carlo(
        BranchingSystem(),
        initial_state={"status": "start"},
        evaluate_properties=properties,
        runs=100,
        max_steps=2,
        seed=17,
        probabilities=probabilities,
    )
    second = monte_carlo(
        BranchingSystem(),
        initial_state={"status": "start"},
        evaluate_properties=properties,
        runs=100,
        max_steps=2,
        seed=17,
        probabilities=probabilities,
    )
    assert first == second
    assert 0.0 < first.violation_rate < 1.0
    assert first.proof_claim is False
    verification = breadth_first(BranchingSystem(), properties)
    comparison = compare_verification_and_simulation(verification, first)
    assert comparison.claims_distinct is True
    assert comparison.verification_status == "counterexample_found"


def test_generated_scenarios_are_review_required_drafts() -> None:
    coverage = coverage_guided_scenarios(
        initial_state={"status": "start"},
        transition_ids=("safe", "unsafe"),
        covered_transition_ids=("safe",),
    )
    assert coverage[0].scheduled_transition_ids == ("unsafe",)
    assert coverage[0].review_status == "review_required"
    derived = derived_scenario_drafts(
        initial_state={"status": "start"},
        ontology_categories=("network_partition",),
        policy_categories=("approval_expiry",),
    )
    assert {item.origin for item in derived} == {"ontology_draft", "policy_draft"}
    assert all(item.review_status == "review_required" for item in derived)
