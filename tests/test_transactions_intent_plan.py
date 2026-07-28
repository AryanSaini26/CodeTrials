from __future__ import annotations

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider
from codetrials.transactions.intents import normalize_intent, validate_intent
from codetrials.transactions.intents.versioning import supersede_intent
from codetrials.transactions.plans import (
    PlanStep,
    RetryRule,
    compare_plans,
    compile_plan,
    freeze_plan,
    supersede_plan,
    validate_plan,
    verify_frozen_plan,
)


def _intent() -> object:
    return {
        "intent_id": "",
        "sponsor_category": "platform_team",
        "sponsor_id_hash": "sha256:sponsor",
        "subject_agent_hash": "sha256:agent",
        "goal_category": "software_release",
        "allowed_outcomes": ["release_prepared", "release_committed"],
        "prohibited_outcomes": ["unapproved_deployment"],
        "resource_categories": ["repository", "ci", "deployment_slot"],
        "authority": {
            "authority_hash": "sha256:authority",
            "passport_hash": "sha256:passport",
            "capability_categories": ["create_check", "stage_release", "deploy_preview"],
            "resource_categories": ["repository", "ci", "deployment_slot"],
            "expires_at": "2026-08-01T14:00:00Z",
        },
        "budget_constraints": {"max_steps": 5, "max_mutations": 3},
        "deadline": "2026-08-01T13:00:00Z",
        "approval_requirements": [{
            "category": "release",
            "required_before_effect_classes": ["irreversible"],
        }],
        "limitations": ["fixture_participants_only"],
    }


def _steps() -> list[PlanStep]:
    return [
        PlanStep(
            step_id="ci",
            participant_id="ci-fixture",
            operation_category="create_check",
            effect_class="idempotent_write",
            resource_category="ci",
            resource_hash="sha256:ci",
            arguments_hash="sha256:ci-args",
            expected_state_category="passed",
            requested_guarantee="effectively_once",
        ),
        PlanStep(
            step_id="stage",
            participant_id="deployment-fixture",
            operation_category="stage_release",
            effect_class="compensable",
            resource_category="deployment_slot",
            resource_hash="sha256:slot",
            arguments_hash="sha256:stage-args",
            dependencies=["ci"],
            compensation_operation="release_slot",
            expected_state_category="staged",
            requested_guarantee="compensable",
        ),
        PlanStep(
            step_id="deploy",
            participant_id="deployment-fixture",
            operation_category="deploy_preview",
            effect_class="irreversible",
            resource_category="deployment_slot",
            resource_hash="sha256:slot",
            arguments_hash="sha256:deploy-args",
            dependencies=["stage"],
            approval_required=True,
            expected_state_category="committed",
            requested_guarantee="at_most_once",
        ),
    ]


def test_intent_normalization_validation_and_supersession() -> None:
    intent = normalize_intent(_intent())
    assert intent.intent_id.startswith("transaction-intent_")
    assert validate_intent(intent).valid
    same = normalize_intent(_intent())
    assert same.intent_id == intent.intent_id
    changed = supersede_intent(intent, {"goal_category": "security_release"})
    assert changed.intent_version == 2
    assert changed.supersedes_intent_hash == hash_obj(intent.model_dump(mode="json"))


def test_compiler_preserves_authority_and_freezes_plan() -> None:
    intent = normalize_intent(_intent())
    plan = compile_plan(
        intent, _steps(), expected_final_state="release_committed", final_step_ids=["deploy"]
    )
    assert validate_plan(plan).valid
    frozen = freeze_plan(
        plan, FixtureProvider(), frozen_at="2026-08-01T12:00:00Z"
    )
    assert verify_frozen_plan(frozen, FixtureProvider())
    assert frozen.plan.status == "frozen"
    assert frozen.plan_hash == hash_obj(frozen.plan.model_dump(mode="json"))


def test_compiler_rejects_invented_authority() -> None:
    intent = normalize_intent(_intent())
    bad = _steps()[0].model_copy(update={"operation_category": "merge_production"})
    with pytest.raises(ValueError, match="invents authority"):
        compile_plan(intent, [bad], expected_final_state="merged")


def test_graph_rejects_cycle_conflict_missing_compensation_and_unsafe_retry() -> None:
    intent = normalize_intent(_intent())
    steps = _steps()
    cyclic = [
        steps[0].model_copy(update={"dependencies": ["deploy"]}),
        *steps[1:],
    ]
    plan = compile_plan(
        intent, cyclic, expected_final_state="release_committed", final_step_ids=["deploy"]
    )
    assert not validate_plan(plan).valid
    missing = steps[1].model_copy(update={"compensation_operation": ""})
    plan = compile_plan(
        intent,
        [steps[0], missing, steps[2]],
        expected_final_state="release_committed",
        final_step_ids=["deploy"],
    )
    assert any("missing compensation" in item for item in validate_plan(plan).errors)
    retry = steps[2].model_copy(update={"retry": RetryRule(max_attempts=2)})
    plan = compile_plan(
        intent,
        [steps[0], steps[1], retry],
        expected_final_state="release_committed",
        final_step_ids=["deploy"],
    )
    assert any("unsafe retry" in item for item in validate_plan(plan).errors)


def test_plan_change_invalidates_approval_and_supersedes() -> None:
    intent = normalize_intent(_intent())
    plan = compile_plan(
        intent, _steps(), expected_final_state="release_committed", final_step_ids=["deploy"]
    )
    changed = supersede_plan(plan, {"expected_final_state": "release_with_warning"})
    comparison = compare_plans(plan, changed)
    assert comparison.approval_invalidated
    assert comparison.changed_fields == ("expected_final_state",)
    assert changed.plan_version == 2
    assert changed.status == "draft"


def test_plan_cli_help_exposes_compiler() -> None:
    result = CliRunner().invoke(app, ["transactions", "plan", "--help"])
    assert result.exit_code == 0
    assert "compile" in result.stdout
    assert "freeze" in result.stdout
