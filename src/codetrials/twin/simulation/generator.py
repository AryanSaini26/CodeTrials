"""Coverage-guided and ontology/policy-derived scenario drafts."""

from __future__ import annotations

from codetrials.twin.exploration.state_hash import ExplorerState
from codetrials.twin.simulation.schema import Scenario


def coverage_guided_scenarios(
    *,
    initial_state: ExplorerState,
    transition_ids: tuple[str, ...],
    covered_transition_ids: tuple[str, ...],
) -> tuple[Scenario, ...]:
    missing = sorted(set(transition_ids) - set(covered_transition_ids))
    return tuple(
        Scenario(
            scenario_id=f"coverage-draft-{index}",
            scenario_category="coverage_guided",
            initial_state=initial_state,
            scheduled_transition_ids=(transition_id,),
            origin="synthetic",
            limitations=("generated_scenario_requires_validation",),
        )
        for index, transition_id in enumerate(missing)
    )


def derived_scenario_drafts(
    *,
    initial_state: ExplorerState,
    ontology_categories: tuple[str, ...] = (),
    policy_categories: tuple[str, ...] = (),
) -> tuple[Scenario, ...]:
    scenarios = [
        Scenario(
            scenario_id=f"ontology-draft-{index}",
            scenario_category=category,
            initial_state=initial_state,
            origin="ontology_draft",
            limitations=("generated_scenario_requires_validation",),
        )
        for index, category in enumerate(sorted(set(ontology_categories)))
    ]
    scenarios.extend(
        Scenario(
            scenario_id=f"policy-draft-{index}",
            scenario_category=category,
            initial_state=initial_state,
            origin="policy_draft",
            limitations=("generated_scenario_requires_validation",),
        )
        for index, category in enumerate(sorted(set(policy_categories)))
    )
    return tuple(scenarios)
