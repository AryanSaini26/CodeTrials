from __future__ import annotations

from codetrials.transactions.plans import (
    FrozenTransactionPlan,
    PlanStep,
    TransactionPlan,
    freeze_plan,
)
from codetrials.twin.information_flow import (
    BoundedExecution,
    FlowEdge,
    FlowNode,
    InformationLabel,
    analyze_source_to_sink,
    check_bounded_noninterference,
)
from codetrials.twin.multiagent import (
    DelegatedAuthority,
    check_authority_conservation,
    compose_transaction_plans,
    explore_interleavings,
    verify_shared_resource_conflicts,
)


def plan(number: int) -> FrozenTransactionPlan:
    step_id = f"release-{number}"
    step = PlanStep(
        step_id=step_id,
        participant_id=f"agent-{number}",
        operation_category="release",
        effect_class="reversible",
        resource_category="deployment",
        resource_hash="shared-deployment",
        arguments_hash=f"arguments-{number}",
        compensation_operation="restore",
        expected_state_category="released",
    )
    transaction = TransactionPlan(
        plan_id=f"plan-{number}",
        intent_hash=f"intent-{number}",
        authority_hash=f"authority-{number}",
        passport_hash=f"passport-{number}",
        steps=[step],
        participant_ids=[f"agent-{number}"],
        final_step_ids=[step_id],
        expected_final_state="released",
    )
    return freeze_plan(
        transaction,
        frozen_at=f"2026-07-28T20:00:0{number}Z",
    )


def test_plan_composition_interleavings_and_resource_conflicts() -> None:
    composition = compose_transaction_plans((plan(1), plan(2)))
    assert len(composition.plan_hashes) == 2
    assert composition.shared_resource_hashes == ("shared-deployment",)
    schedules = explore_interleavings(composition, max_schedules=10)
    assert schedules.schedules_explored == 2
    assert schedules.complete_within_bound is True
    conflicts = verify_shared_resource_conflicts(composition)
    assert len(conflicts) == 1
    assert conflicts[0].requires_serialization is True


def test_authority_conservation_and_circular_delegation_fail_closed() -> None:
    result = check_authority_conservation(
        (
            DelegatedAuthority(
                agent_category="root",
                authority_categories=("read", "release"),
            ),
            DelegatedAuthority(
                agent_category="child",
                parent_agent_category="root",
                authority_categories=("read", "admin"),
            ),
            DelegatedAuthority(
                agent_category="loop-a",
                parent_agent_category="loop-b",
                authority_categories=("read",),
            ),
            DelegatedAuthority(
                agent_category="loop-b",
                parent_agent_category="loop-a",
                authority_categories=("read",),
            ),
        )
    )
    assert result.conserved is False
    assert result.expanded_agent_categories == ("child",)
    assert result.circular_delegation_paths == (("loop-a", "loop-b"),)


def test_information_flow_and_bounded_noninterference() -> None:
    flow = analyze_source_to_sink(
        (
            FlowNode(
                node_id="secret-source",
                declared_label=InformationLabel.SECRETS_ADJACENT,
                node_category="credential_broker",
            ),
            FlowNode(
                node_id="public-sink",
                declared_label=InformationLabel.PUBLIC,
                maximum_accepted_label=InformationLabel.PUBLIC,
                node_category="public_network",
            ),
        ),
        (
            FlowEdge(
                source_node_id="secret-source",
                target_node_id="public-sink",
                transition_id="send",
            ),
        ),
    )
    assert flow.status == "blocked"
    assert flow.findings[0].category == "source_to_sink_policy_violation"
    executions = (
        BoundedExecution(
            execution_id="run-a",
            low_input_hash="low-input",
            high_input_category="secret-a",
            low_observation_hash="output-a",
        ),
        BoundedExecution(
            execution_id="run-b",
            low_input_hash="low-input",
            high_input_category="secret-b",
            low_observation_hash="output-b",
        ),
    )
    result = check_bounded_noninterference(executions)
    assert result.status == "counterexample_found"
    assert result.proof_claim == "bounded_over_declared_execution_set"
    assert "covert" in result.limitations[1]
