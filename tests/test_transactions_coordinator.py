from __future__ import annotations

from codetrials.exchange.common import hash_obj
from codetrials.transactions.coordinator import (
    FixtureParticipant,
    TransactionCoordinator,
    abort_prepared,
    prepare_transaction,
)
from codetrials.transactions.coordinator.commit import commit_prepared, detect_partial_commit
from codetrials.transactions.coordinator.scheduler import commit_batches
from codetrials.transactions.coordinator.state_machine import finalize_transaction
from codetrials.transactions.intents import normalize_intent
from codetrials.transactions.plans import PlanStep, TransactionPlan, compile_plan


def _plan() -> TransactionPlan:
    intent = normalize_intent({
        "intent_id": "",
        "sponsor_category": "platform_team",
        "sponsor_id_hash": "sha256:sponsor",
        "subject_agent_hash": "sha256:agent",
        "goal_category": "release",
        "allowed_outcomes": ["committed"],
        "prohibited_outcomes": ["unapproved"],
        "resource_categories": ["ci", "deployment"],
        "authority": {
            "authority_hash": "sha256:authority",
            "passport_hash": "sha256:passport",
            "capability_categories": ["check", "deploy"],
            "resource_categories": ["ci", "deployment"],
            "expires_at": "2026-08-01T14:00:00Z",
        },
        "budget_constraints": {},
        "deadline": "2026-08-01T13:00:00Z",
    })
    steps = [
        PlanStep(
            step_id="ci",
            participant_id="ci-fixture",
            operation_category="check",
            effect_class="idempotent_write",
            resource_category="ci",
            resource_hash="sha256:ci",
            arguments_hash="sha256:ci-args",
            expected_state_category="passed",
        ),
        PlanStep(
            step_id="deploy",
            participant_id="deploy-fixture",
            operation_category="deploy",
            effect_class="irreversible",
            resource_category="deployment",
            resource_hash="sha256:deploy",
            arguments_hash="sha256:deploy-args",
            dependencies=["ci"],
            approval_required=True,
            expected_state_category="deployed",
            requested_guarantee="at_most_once",
        ),
    ]
    return compile_plan(intent, steps, expected_final_state="committed", final_step_ids=["deploy"])


def _inputs(plan: TransactionPlan) -> tuple[dict[str, str], dict[str, str]]:
    ids = [step.step_id for step in plan.steps]
    return (
        {step_id: f"fingerprint-{step_id}" for step_id in ids},
        {step_id: f"permit-{step_id}" for step_id in ids},
    )


def test_prepare_commit_and_human_barrier_success() -> None:
    plan = _plan()
    participants = {
        "ci-fixture": FixtureParticipant("ci-fixture"),
        "deploy-fixture": FixtureParticipant("deploy-fixture"),
    }
    fingerprints, permits = _inputs(plan)
    result = TransactionCoordinator(
        plan, hash_obj(plan.model_dump(mode="json")), participants
    ).execute_fixture(
        transaction_id="transaction-1",
        fingerprints=fingerprints,
        permit_hashes=permits,
        approvals={"deploy"},
        requested_at="2026-08-01T12:01:00Z",
    )
    assert result.final_state == "committed"
    assert set(result.committed) == {"ci", "deploy"}
    assert commit_batches(plan) == (("ci",), ("deploy",))


def test_missing_approval_never_commits_irreversible_step() -> None:
    plan = _plan()
    participants = {
        "ci-fixture": FixtureParticipant("ci-fixture"),
        "deploy-fixture": FixtureParticipant("deploy-fixture"),
    }
    fingerprints, permits = _inputs(plan)
    result = TransactionCoordinator(
        plan, hash_obj(plan.model_dump(mode="json")), participants
    ).execute_fixture(
        transaction_id="transaction-1",
        fingerprints=fingerprints,
        permit_hashes=permits,
        approvals=set(),
        requested_at="2026-08-01T12:01:00Z",
    )
    assert result.final_state == "manual_recovery_required"
    assert "TRANSACTION_APPROVAL_MISSING" in result.committed["deploy"].reason_codes


def test_prepare_token_expiry_and_abort() -> None:
    plan = _plan()
    participants = {
        "ci-fixture": FixtureParticipant(
            "ci-fixture", token_expires_at="2026-08-01T12:00:30Z"
        ),
        "deploy-fixture": FixtureParticipant("deploy-fixture"),
    }
    fingerprints, permits = _inputs(plan)
    prepared = prepare_transaction(
        transaction_id="transaction-1",
        plan=plan,
        plan_hash="sha256:plan",
        participants=participants,
        fingerprints=fingerprints,
        requested_at="2026-08-01T12:00:00Z",
    )
    results = commit_prepared(
        transaction_id="transaction-1",
        plan=plan,
        plan_hash="sha256:plan",
        participants=participants,
        prepared=prepared,
        fingerprints=fingerprints,
        permit_hashes=permits,
        approvals={"deploy"},
        requested_at="2026-08-01T12:01:00Z",
    )
    assert "TRANSACTION_PREPARE_TOKEN_EXPIRED" in results["ci"].reason_codes
    aborted = abort_prepared(
        transaction_id="transaction-1",
        plan_hash="sha256:plan",
        participants=participants,
        prepared=prepared,
        requested_at="2026-08-01T12:00:10Z",
    )
    assert set(aborted) == {"ci", "deploy"}


def test_unknown_and_partial_outcomes_never_report_success() -> None:
    plan = _plan()
    participants = {
        "ci-fixture": FixtureParticipant("ci-fixture"),
        "deploy-fixture": FixtureParticipant(
            "deploy-fixture", commit_status="outcome_unknown"
        ),
    }
    fingerprints, permits = _inputs(plan)
    result = TransactionCoordinator(
        plan, "sha256:plan", participants
    ).execute_fixture(
        transaction_id="transaction-1",
        fingerprints=fingerprints,
        permit_hashes=permits,
        approvals={"deploy"},
        requested_at="2026-08-01T12:01:00Z",
    )
    assert result.final_state == "outcome_uncertain"
    assert detect_partial_commit(plan, result.committed)
    final_state, _ = finalize_transaction(plan, result.committed)
    assert final_state != "committed"
