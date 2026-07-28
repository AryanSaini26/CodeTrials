from __future__ import annotations

from codetrials.exchange.signing import FixtureProvider
from codetrials.transactions.compensation import (
    CompensationContract,
    FixtureCompensationParticipant,
    compile_compensation_plan,
    execute_compensation,
)
from codetrials.transactions.compensation.manual import build_manual_recovery_package
from codetrials.transactions.compensation.receipts import (
    build_compensation_receipt,
    verify_compensation_receipt,
)
from codetrials.transactions.compensation.verification import verify_compensation
from codetrials.transactions.intents import normalize_intent
from codetrials.transactions.plans import PlanStep, compile_plan


def _plan():
    intent = normalize_intent({
        "intent_id": "",
        "sponsor_category": "platform",
        "sponsor_id_hash": "sha256:sponsor",
        "subject_agent_hash": "sha256:agent",
        "goal_category": "release",
        "allowed_outcomes": ["released"],
        "prohibited_outcomes": ["unapproved"],
        "resource_categories": ["slot", "release"],
        "authority": {
            "authority_hash": "sha256:authority",
            "passport_hash": "sha256:passport",
            "capability_categories": ["stage", "publish"],
            "resource_categories": ["slot", "release"],
            "expires_at": "2026-08-01T14:00:00Z",
        },
        "budget_constraints": {},
        "deadline": "2026-08-01T13:00:00Z",
    })
    steps = [
        PlanStep(
            step_id="stage",
            participant_id="deploy",
            operation_category="stage",
            effect_class="compensable",
            resource_category="slot",
            resource_hash="sha256:slot",
            arguments_hash="sha256:stage",
            compensation_operation="unstage",
            expected_state_category="staged",
        ),
        PlanStep(
            step_id="publish",
            participant_id="release",
            operation_category="publish",
            effect_class="irreversible",
            resource_category="release",
            resource_hash="sha256:release",
            arguments_hash="sha256:publish",
            dependencies=["stage"],
            approval_required=True,
            expected_state_category="published",
            requested_guarantee="at_most_once",
        ),
    ]
    return compile_plan(intent, steps, expected_final_state="released", final_step_ids=["publish"])


def _contract() -> CompensationContract:
    return CompensationContract(
        contract_id="compensation-stage",
        original_step_id="stage",
        participant_id="deploy",
        compensation_operation="unstage",
        required_evidence_hashes=["sha256:commit-receipt"],
        idempotency_support=["idempotency_key"],
        precondition_hash="sha256:precondition",
        expires_at="2026-08-01T13:00:00Z",
        expected_residual_state="slot_released",
    )


def test_dependency_aware_compensation_and_irreversible_manual_recovery() -> None:
    plan = _plan()
    compensation = compile_compensation_plan(
        transaction_id="transaction-1",
        plan=plan,
        plan_hash="sha256:plan",
        committed_step_ids={"stage", "publish"},
        contracts=[_contract()],
    )
    assert compensation.execution_order == ["stage"]
    assert compensation.irreversible_step_ids == ["publish"]
    assert compensation.status == "manual_recovery_required"
    state, results = execute_compensation(
        compensation,
        {"deploy": FixtureCompensationParticipant()},
        approvals=set(),
        now="2026-08-01T12:10:00Z",
    )
    assert state == "compensation_partial"
    assert results["stage"].status == "compensated"
    package = build_manual_recovery_package(
        compensation, results, created_at="2026-08-01T12:11:00Z"
    )
    assert package["unresolved_step_ids"] == ["publish"]


def test_compensation_idempotency_partial_failure_and_receipt() -> None:
    plan = _plan()
    compensation = compile_compensation_plan(
        transaction_id="transaction-1",
        plan=plan,
        plan_hash="sha256:plan",
        committed_step_ids={"stage"},
        contracts=[_contract()],
    )
    state, results = execute_compensation(
        compensation,
        {"deploy": FixtureCompensationParticipant(fail_steps={"stage"})},
        approvals=set(),
        now="2026-08-01T12:10:00Z",
    )
    assert state == "compensation_partial"
    state, retried = execute_compensation(
        compensation,
        {"deploy": FixtureCompensationParticipant()},
        approvals=set(),
        now="2026-08-01T12:11:00Z",
        prior_results=results,
    )
    assert state == "compensated"
    assert verify_compensation(
        _contract(), retried["stage"], observed_residual_state="slot_released"
    )
    receipt = build_compensation_receipt(
        transaction_id="transaction-1",
        plan_hash="sha256:plan",
        contract=_contract().model_dump(mode="json"),
        execution=retried["stage"],
        signed_at="2026-08-01T12:12:00Z",
    )
    assert verify_compensation_receipt(receipt, FixtureProvider())


def test_expired_or_missing_approval_is_never_auto_compensated() -> None:
    plan = _plan()
    contract = _contract().model_copy(update={"human_approval_required": True})
    compensation = compile_compensation_plan(
        transaction_id="transaction-1",
        plan=plan,
        plan_hash="sha256:plan",
        committed_step_ids={"stage"},
        contracts=[contract],
    )
    _, missing = execute_compensation(
        compensation,
        {"deploy": FixtureCompensationParticipant()},
        approvals=set(),
        now="2026-08-01T12:10:00Z",
    )
    assert missing["stage"].status == "approval_required"
    _, expired = execute_compensation(
        compensation,
        {"deploy": FixtureCompensationParticipant()},
        approvals={"stage"},
        now="2026-08-02T12:10:00Z",
    )
    assert expired["stage"].status == "expired"
