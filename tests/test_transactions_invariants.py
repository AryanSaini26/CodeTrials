from __future__ import annotations

from codetrials.exchange.signing import FixtureProvider
from codetrials.transactions.invariants import (
    InvariantContext,
    compile_invariants,
    evaluate_invariants,
    gate_irreversible_step,
    issue_approval,
)
from codetrials.transactions.invariants.budgets import BudgetCounters
from codetrials.transactions.plans import PlanStep


def _irreversible_step() -> PlanStep:
    return PlanStep(
        step_id="publish",
        participant_id="release",
        operation_category="publish",
        effect_class="irreversible",
        resource_category="release",
        resource_hash="sha256:release",
        arguments_hash="sha256:arguments",
        approval_required=True,
        expected_state_category="published",
    )


def test_compiles_and_evaluates_required_lifecycle_invariants() -> None:
    invariants = compile_invariants([
        {
            "invariant_id": "ci-before-deploy",
            "kind": "required_state",
            "description_category": "ci_gate",
            "checkpoints": ["before_prepare", "before_commit"],
            "subject_category": "ci",
            "expected_state_category": "passed",
        },
        {
            "invariant_id": "no-authority-expansion",
            "kind": "authority_no_expansion",
            "checkpoints": ["before_prepare", "after_commit", "before_finalization"],
            "subject_category": "authority",
        },
    ])
    passing = InvariantContext(
        state_categories={"ci": "passed"},
        original_authority_hash="sha256:authority",
        current_authority_hash="sha256:authority",
    )
    for checkpoint in ("before_prepare", "before_commit", "after_commit", "before_finalization"):
        assert evaluate_invariants(invariants, checkpoint, passing).passed  # type: ignore[arg-type]
    changed = passing.model_copy(update={"current_authority_hash": "sha256:expanded"})
    result = evaluate_invariants(invariants, "after_commit", changed)
    assert result.blocking
    assert result.violated_invariant_ids == ["no-authority-expansion"]


def test_budget_invariants_apply_source_free_limits_after_compensation() -> None:
    invariants = compile_invariants([
        {
            "invariant_id": "mutation-budget",
            "kind": "budget",
            "checkpoints": ["after_commit", "after_compensation"],
            "subject_category": "mutation_count",
            "maximum": 2,
        },
        {
            "invariant_id": "financial-authority-budget",
            "kind": "budget",
            "checkpoints": ["before_commit"],
            "subject_category": "financial_authority_bucket",
            "maximum": 1,
        },
    ])
    context = InvariantContext(
        budget=BudgetCounters(mutation_count=3, financial_authority_bucket=1)
    )
    result = evaluate_invariants(invariants, "after_compensation", context)
    assert result.blocking
    assert result.violated_invariant_ids == ["mutation-budget"]
    assert evaluate_invariants(invariants, "before_commit", context).passed


def test_irreversible_approval_is_signed_scoped_expiring_and_plan_bound() -> None:
    provider = FixtureProvider()
    approval = issue_approval(
        approval_id="approval-release",
        scope="production_release",
        approver_hash="sha256:approver",
        plan_hash="sha256:plan-v1",
        step_ids=["publish"],
        expires_at="2026-08-01T13:00:00Z",
        condition_categories=["ci_passed"],
        provider=provider,
    )
    allowed = gate_irreversible_step(
        _irreversible_step(),
        plan_hash="sha256:plan-v1",
        approvals=[approval],
        providers={provider.key_id(): provider},
        now="2026-08-01T12:00:00Z",
        satisfied_conditions={"ci_passed"},
    )
    assert allowed.allowed
    changed_plan = gate_irreversible_step(
        _irreversible_step(),
        plan_hash="sha256:plan-v2",
        approvals=[approval],
        providers={provider.key_id(): provider},
        now="2026-08-01T12:00:00Z",
        satisfied_conditions={"ci_passed"},
    )
    assert not changed_plan.allowed
    expired = gate_irreversible_step(
        _irreversible_step(),
        plan_hash="sha256:plan-v1",
        approvals=[approval],
        providers={provider.key_id(): provider},
        now="2026-08-01T14:00:00Z",
        satisfied_conditions={"ci_passed"},
    )
    assert not expired.allowed

