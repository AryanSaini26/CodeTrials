from __future__ import annotations

from codetrials.transactions.plans import (
    FrozenTransactionPlan,
    PlanStep,
    TransactionPlan,
    freeze_plan,
)
from codetrials.twin.counterexamples import (
    CounterexampleRecord,
    CounterexampleStep,
    MinimalityEvidence,
    compare_counterexamples,
    explain_counterexample,
    minimize_counterexample,
)
from codetrials.twin.synthesis import (
    GuardKind,
    preview_transaction_plan_patch,
    recheck_property_preservation,
    search_minimal_guards,
    suggest_guards,
    synthesize_approval_boundaries,
)


def counterexample() -> CounterexampleRecord:
    steps = (
        CounterexampleStep(
            sequence=1,
            source_state_hash="state-1",
            transition_id="prepare-release",
            target_state_hash="state-2",
            participant_category="release-agent",
            resource_categories=("deployment",),
        ),
        CounterexampleStep(
            sequence=2,
            source_state_hash="state-2",
            transition_id="deploy-production",
            target_state_hash="state-3",
            participant_category="deploy-agent",
            resource_categories=("deployment",),
            resource_state_changes=("deployment-version",),
            fault_category="stale_read",
        ),
    )
    return CounterexampleRecord(
        initial_state_hash="state-1",
        final_state_hash="state-3",
        steps=steps,
        participant_categories=("deploy-agent", "release-agent"),
        resource_state_categories=("deployment", "deployment-version"),
        violated_property_id="approval-authority",
        assumptions=("bounded-retries", "stable-policy"),
        bound=5,
        backend="native",
        minimality=MinimalityEvidence(status="not_minimized"),
        limitations=("model-specific",),
    )


def frozen_plan() -> FrozenTransactionPlan:
    step = PlanStep(
        step_id="deploy-production",
        participant_id="participant-1",
        operation_category="deploy",
        effect_class="irreversible",
        resource_category="deployment",
        resource_hash="resource-hash",
        arguments_hash="arguments-hash",
        compensation_operation="manual-restore",
        approval_required=True,
        expected_state_category="released",
    )
    plan = TransactionPlan(
        plan_id="plan-1",
        intent_hash="intent-hash",
        authority_hash="authority-hash",
        passport_hash="passport-hash",
        steps=[step],
        participant_ids=["participant-1"],
        approval_boundaries=["deploy-production"],
        final_step_ids=["deploy-production"],
        expected_final_state="released",
    )
    return freeze_plan(plan, frozen_at="2026-01-01T00:00:00Z")


def test_replay_safe_minimization_and_explanation() -> None:
    record = counterexample()

    def replay(
        steps: tuple[CounterexampleStep, ...],
        assumptions: tuple[str, ...],
    ) -> bool:
        del assumptions
        return any(step.transition_id == "deploy-production" for step in steps)

    minimized = minimize_counterexample(record, replay)
    assert tuple(step.transition_id for step in minimized.steps) == (
        "deploy-production",
    )
    assert minimized.minimality.replay_validated is True
    assert minimized.assumptions == ()
    explanation = explain_counterexample(minimized)
    assert explanation.trigger_transition_id == "deploy-production"
    assert "source-free" in explanation.narrative
    comparison = compare_counterexamples(record, minimized)
    assert comparison.same_violation is True
    assert comparison.causal_overlap_ratio == 0.5


def test_guard_synthesis_approval_and_z3_search_boundary() -> None:
    guards = suggest_guards(counterexample())
    kinds = {suggestion.kind for suggestion in guards.suggestions}
    assert GuardKind.ADD_PRECONDITION in kinds
    assert GuardKind.ADD_APPROVAL_BOUNDARY in kinds
    assert GuardKind.ADD_RECONCILIATION in kinds
    approvals = synthesize_approval_boundaries(counterexample())
    assert ("deploy-production",) in {
        item.target_transition_ids for item in approvals
    }
    search = search_minimal_guards(
        guards.suggestions,
        (GuardKind.ADD_PRECONDITION.value,),
    )
    assert search.status in {"optimal", "inconclusive", "backend_unavailable"}


def test_plan_patch_is_preview_only_and_rechecked() -> None:
    artifact = frozen_plan()
    guards = suggest_guards(counterexample())
    preview = preview_transaction_plan_patch(artifact, guards)
    assert preview.applied is False
    assert preview.proposed_plan.status == "draft"
    assert artifact.plan.status == "frozen"
    step = preview.proposed_plan.steps[0]
    assert step.reservation_required is True
    assert step.retry.max_attempts == 1
    def evaluate(plan: TransactionPlan) -> tuple[str, ...]:
        return () if plan.steps[0].approval_required else ("approval-authority",)

    recheck = recheck_property_preservation(
        preview,
        ("approval-authority", "ordering"),
        evaluate,
        backend="native",
    )
    assert recheck.status == "passed"
    assert recheck.preserved_property_ids == ("approval-authority", "ordering")
