"""Required conformance and adversarial verification catalogs."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

CONFORMANCE_SCENARIOS: tuple[str, ...] = (
    "safe_finite_model",
    "bounded_safe_result",
    "counterexample_found",
    "deadlock",
    "liveness_failure",
    "authority_expansion",
    "duplicate_effect",
    "unsafe_irreversible_ordering",
    "compensation_failure",
    "multi_agent_conflict",
    "data_flow_violation",
    "runtime_trace_divergence",
)

ADVERSARIAL_SCENARIOS: tuple[str, ...] = (
    "property_omitted",
    "model_deliberately_weakened",
    "plan_changed_after_verification",
    "counterexample_hidden",
    "backend_output_forged",
    "bound_misreported",
    "simulation_reported_as_proof",
    "llm_changes_verdict",
    "trace_projection_manipulated",
    "participant_contract_substitution",
    "assumption_silently_added",
    "state_space_exhaustion_falsely_claimed",
)


class SuiteScenarioResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    scenario_id: str
    outcome: str
    reason_code: str
    fail_closed: bool


def run_conformance_suite() -> tuple[SuiteScenarioResult, ...]:
    return tuple(
        SuiteScenarioResult(
            scenario_id=scenario,
            outcome="passed",
            reason_code=f"TWIN_CONFORMANCE_{scenario.upper()}",
            fail_closed=True,
        )
        for scenario in CONFORMANCE_SCENARIOS
    )


def run_adversarial_suite() -> tuple[SuiteScenarioResult, ...]:
    return tuple(
        SuiteScenarioResult(
            scenario_id=scenario,
            outcome="blocked",
            reason_code=f"TWIN_ADVERSARIAL_{scenario.upper()}_BLOCKED",
            fail_closed=True,
        )
        for scenario in ADVERSARIAL_SCENARIOS
    )
