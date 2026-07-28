from __future__ import annotations

import pytest

from codetrials.transactions.backends import NativeLocalBackend, WorkflowSubmission
from codetrials.transactions.backends.dbos import map_dbos
from codetrials.transactions.backends.restate import map_restate
from codetrials.transactions.backends.serverless_workflow import (
    export_serverless_workflow,
    import_serverless_workflow,
)
from codetrials.transactions.backends.temporal import map_temporal
from codetrials.transactions.intents import normalize_intent
from codetrials.transactions.plans import PlanStep, compile_plan
from codetrials.transactions.telemetry import transaction_cloudevent, transaction_span


def _submission() -> WorkflowSubmission:
    return WorkflowSubmission(
        transaction_id="transaction-1",
        plan_hash="sha256:plan",
        backend_workflow_id="workflow-1",
        step_ids=["stage", "publish"],
        retry_policy={"max_attempts": 2, "retryable_categories": ["timeout"]},
        search_attributes={"EnvironmentCategory": "fixture"},
    )


def _plan():
    intent = normalize_intent({
        "intent_id": "",
        "sponsor_category": "platform",
        "sponsor_id_hash": "sha256:sponsor",
        "subject_agent_hash": "sha256:agent",
        "goal_category": "release",
        "allowed_outcomes": ["released"],
        "prohibited_outcomes": ["unapproved"],
        "resource_categories": ["slot"],
        "authority": {
            "authority_hash": "sha256:authority",
            "passport_hash": "sha256:passport",
            "capability_categories": ["stage"],
            "resource_categories": ["slot"],
            "expires_at": "2026-08-01T14:00:00Z",
        },
        "budget_constraints": {},
        "deadline": "2026-08-01T13:00:00Z",
    })
    step = PlanStep(
        step_id="stage",
        participant_id="deploy",
        operation_category="stage",
        effect_class="reversible",
        resource_category="slot",
        resource_hash="sha256:slot",
        arguments_hash="sha256:args",
        expected_state_category="staged",
    )
    return compile_plan(intent, [step], expected_final_state="staged")


def test_native_backend_is_idempotent_and_recovers_from_journal_head() -> None:
    backend = NativeLocalBackend()
    first = backend.submit(_submission())
    assert backend.submit(_submission()) == first
    assert backend.signal("workflow-1", "approval", "sha256:value")
    recovered = backend.recover("workflow-1", "sha256:journal-head")
    assert recovered.status == "running"
    assert recovered.journal_head_hash == "sha256:journal-head"


def test_external_backend_mappings_preserve_ownership_and_idempotency() -> None:
    temporal = map_temporal(
        _submission(), {"stage": "sha256:stage", "publish": "sha256:publish"}
    )
    assert temporal.retry_policy["unknown_outcome_retry"] is False
    assert temporal.activity_idempotency_keys["stage"] == "sha256:stage"
    restate = map_restate(_submission())
    assert restate.effect_guarantee == "participant_contract_dependent"
    dbos = map_dbos(_submission(), "codetrials-transactions")
    assert dbos.transaction_semantics_owner == "codetrials"


def test_serverless_workflow_round_trip_declares_semantic_gaps() -> None:
    exported = export_serverless_workflow(_plan())
    assert exported.semantic_gaps
    imported = import_serverless_workflow(exported.document)
    assert "import_does_not_infer_authority" in imported.semantic_gaps


def test_cloudevents_and_spans_are_source_free() -> None:
    event = transaction_cloudevent(
        event_id="event-1",
        event_type="commit",
        transaction_id="transaction-1",
        timestamp="2026-08-01T13:00:00Z",
        attributes={"step_category": "release", "passed": True},
    )
    assert event.specversion == "1.0"
    span = transaction_span(
        trace_id="trace-1",
        span_id="span-1",
        stage="reconciliation",
        started_at="2026-08-01T13:00:00Z",
        ended_at="2026-08-01T13:00:01Z",
        status="ok",
        attributes={"outcome_category": "definitely_applied"},
    )
    assert not span.raw_content_recorded
    with pytest.raises(ValueError, match="forbidden"):
        transaction_span(
            trace_id="trace-1",
            span_id="span-2",
            stage="commit",
            started_at="2026-08-01T13:00:00Z",
            ended_at="2026-08-01T13:00:01Z",
            status="error",
            attributes={"prompt": "not allowed"},
        )

