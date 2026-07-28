from __future__ import annotations

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.exchange.common import hash_obj
from codetrials.transactions.plans import (
    FrozenTransactionPlan,
    PlanStep,
    TransactionPlan,
)
from codetrials.twin.imports.a2a import import_a2a_card
from codetrials.twin.imports.asyncapi import import_asyncapi
from codetrials.twin.imports.kubernetes import import_kubernetes_fixture
from codetrials.twin.imports.mcp import import_mcp_tools
from codetrials.twin.imports.openapi import import_openapi
from codetrials.twin.imports.sql import import_sql_summary
from codetrials.twin.imports.telemetry import import_trace_projection
from codetrials.twin.imports.transactions import import_frozen_transaction


def frozen_plan() -> FrozenTransactionPlan:
    step = PlanStep(
        step_id="deploy",
        participant_id="participant-a",
        operation_category="deploy",
        effect_class="conditionally_idempotent_write",
        resource_category="deployment_environment",
        resource_hash="a" * 64,
        arguments_hash="b" * 64,
        precondition_ids=["version"],
        reservation_required=True,
        approval_required=True,
        expected_state_category="deployed",
    )
    plan = TransactionPlan(
        plan_id="plan-a",
        intent_hash="c" * 64,
        authority_hash="d" * 64,
        passport_hash="e" * 64,
        steps=[step],
        participant_ids=["participant-a"],
        precondition_ids=["version"],
        reservation_ids=["lease"],
        final_step_ids=["deploy"],
        expected_final_state="deployed",
        status="frozen",
    )
    plan_hash = hash_obj(plan.model_dump(mode="json"))
    return FrozenTransactionPlan(
        plan=plan,
        plan_hash=plan_hash,
        frozen_at="2026-07-28T10:00:00Z",
        signer={"provider": "fixture"},
        signature="fixture-signature",
    )


def test_frozen_transaction_import_binds_v49_safety_primitives() -> None:
    draft = import_frozen_transaction(frozen_plan())
    assert draft.review_status == "review_required"
    assert draft.artifact_hash == frozen_plan().plan_hash
    assert set(draft.constraints) == {
        "approval_boundaries",
        "reservations",
        "resource_preconditions",
    }
    assert draft.transitions[0].precondition_categories == (
        "approval",
        "reservation",
        "resource_precondition",
    )
    tampered = frozen_plan().model_copy(update={"plan_hash": "0" * 64})
    with pytest.raises(ValueError, match="hash mismatch"):
        import_frozen_transaction(tampered)


def test_openapi_and_asyncapi_imports_are_source_free_review_drafts() -> None:
    openapi = import_openapi({
        "paths": {
            "/private/path": {
                "put": {
                    "parameters": [{"name": "If-Match", "in": "header"}],
                    "responses": {"200": {}, "412": {}},
                    "x-idempotent": True,
                }
            }
        }
    })
    assert openapi.review_status == "review_required"
    assert openapi.transitions[0].precondition_categories == (
        "conditional_request",
        "declared_idempotency",
    )
    assert "/private/path" not in openapi.model_dump_json()
    asyncapi = import_asyncapi({"channels": {"private.topic": {"publish": {}, "subscribe": {}}}})
    assert len(asyncapi.transitions) == 2
    assert "private.topic" not in asyncapi.model_dump_json()


def test_protocol_sql_kubernetes_and_trace_import_boundaries() -> None:
    mcp = import_mcp_tools({
        "tools": [{"name": "private-name", "annotations": {"readOnlyHint": True}}]
    })
    assert mcp.transitions[0].effect_category == "read_only"
    assert "private-name" not in mcp.model_dump_json()
    a2a = import_a2a_card({"skills": [{"id": "private-skill"}]})
    assert a2a.transitions[0].effect_category == "delegated_unknown"
    with pytest.raises(ValueError, match="approved schema summary"):
        import_sql_summary({"tables": []})
    sql = import_sql_summary({
        "approved_summary": True,
        "tables": [{"category": "record", "primary_key": True, "version_column": True}],
    })
    assert set(sql.constraints) == {"optimistic_concurrency", "primary_key"}
    kubernetes = import_kubernetes_fixture({"kind": "Deployment", "metadata": {"name": "private"}})
    assert kubernetes.constraints == ("resource_version", "bounded_replicas")
    assert "private" not in kubernetes.model_dump_json()
    trace = import_trace_projection([
        {"transition_category": "commit", "participant_category": "deployment"}
    ])
    assert trace.review_status == "review_required"
    assert "observations_cannot_silently_change_approved_model" in trace.limitations


def test_model_import_cli_surface() -> None:
    result = CliRunner().invoke(app, ["twin", "model", "--help"])
    assert result.exit_code == 0
    assert "import-transaction" in result.stdout
