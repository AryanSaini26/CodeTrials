from __future__ import annotations

import pytest

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider
from codetrials.transactions.journal import JournalEvent
from codetrials.twin.calibration import (
    approve_model_update,
    calibrate_observations,
    propose_model_update,
)
from codetrials.twin.conformance import (
    ModeledTransition,
    ModelTraceContract,
    OnlinePropertyMonitor,
    RuntimeTraceEvent,
    RuntimeTraceProjection,
    build_conformance_record,
    check_trace_conformance,
    model_drift_signal,
    project_journal,
    verify_conformance_record,
)


def projection() -> RuntimeTraceProjection:
    return RuntimeTraceProjection(
        transaction_hash="transaction-hash",
        plan_hash="plan-hash",
        events=(
            RuntimeTraceEvent(
                sequence=1,
                transition_id="prepare",
                participant_category="release-agent",
                source_state_hash="state-a",
                target_state_hash="state-b",
                outcome_category="success",
                duration_bucket="fast",
                source_category="transaction_journal",
                evidence_hash="event-a",
            ),
            RuntimeTraceEvent(
                sequence=2,
                transition_id="deploy",
                participant_category="deploy-agent",
                source_state_hash="state-b",
                target_state_hash="state-c",
                outcome_category="timeout",
                duration_bucket="slow",
                source_category="transaction_receipt",
                evidence_hash="event-b",
            ),
        ),
        source_categories=("transaction_journal", "transaction_receipt"),
    )


def contract() -> ModelTraceContract:
    return ModelTraceContract(
        model_hash="model-hash",
        plan_hash="plan-hash",
        transitions=(
            ModeledTransition(
                transition_id="prepare",
                expected_source_state_hash="state-a",
                expected_target_state_hash="state-b",
            ),
            ModeledTransition(
                transition_id="deploy",
                alternative_transition_ids=("deploy-canary",),
                expected_source_state_hash="state-b",
                expected_target_state_hash="state-c",
            ),
        ),
    )


def test_journal_projection_conformance_monitor_and_record() -> None:
    event = JournalEvent(
        transaction_id="transaction-1",
        sequence=1,
        event_id="event-1",
        event_type="step_executed",
        occurred_at="2026-07-28T20:00:00Z",
        plan_hash="plan-hash",
        step_id="prepare",
        participant_id="release-agent",
        payload={"step_state": "success"},
        previous_hash="",
        event_hash="journal-event-hash",
    )
    projected = project_journal([event])
    assert projected.events[0].transition_id == "prepare"
    result = check_trace_conformance(projection(), contract())
    assert result.status == "conforming"
    provider = FixtureProvider()
    record = build_conformance_record(
        result,
        envelope_hash="envelope-hash",
        evaluated_at="2026-07-28T21:00:00Z",
        provider=provider,
    )
    assert verify_conformance_record(record, provider) is True
    monitor = OnlinePropertyMonitor(
        ("approval",),
        lambda observed: ("approval",) if observed.transition_id == "deploy" else (),
    )
    assert monitor.observe(projection().events[1]) == ("approval",)


def test_conformance_detects_alternatives_unknowns_and_violations() -> None:
    observed = projection().events[1].model_copy(
        update={
            "transition_id": "deploy-canary",
            "observation_status": "unknown",
            "property_violation_ids": ("authorization",),
        }
    )
    altered = projection().model_copy(update={"events": (projection().events[0], observed)})
    result = check_trace_conformance(altered, contract())
    assert result.status == "property_violation"
    assert {finding.category for finding in result.findings} >= {
        "unknown_observation",
        "property_violation",
    }


def test_calibration_never_weakens_properties_and_uses_existing_signal() -> None:
    report = calibrate_observations((projection(), projection()))
    deploy = next(
        item for item in report.transitions if item.transition_id == "deploy"
    )
    assert deploy.observed_frequency == 0.5
    assert deploy.failure_distribution == {"timeout": 2}
    blocked = propose_model_update(
        current_model_hash="model-a",
        proposed_model_hash="model-b",
        current_property_hashes=("property-a", "property-b"),
        proposed_property_hashes=("property-a",),
        calibration_hash=hash_obj(report.model_dump(mode="json")),
    )
    assert blocked.status == "blocked_property_weakening"
    with pytest.raises(ValueError, match="property weakening"):
        approve_model_update(
            blocked,
            approved_by_category="model-owner",
            approved_at="2026-07-28T21:00:00Z",
            confirm=True,
        )
    safe = propose_model_update(
        current_model_hash="model-a",
        proposed_model_hash="model-b",
        current_property_hashes=("property-a",),
        proposed_property_hashes=("property-a", "property-b"),
        calibration_hash="calibration-hash",
    )
    approved = approve_model_update(
        safe,
        approved_by_category="model-owner",
        approved_at="2026-07-28T21:00:00Z",
        confirm=True,
    )
    assert approved.approval_hash
    signal = model_drift_signal(
        subject_agent_hash="agent-hash",
        issuer_reference="issuer-hash",
        previous_status="healthy",
        current_status="at_risk",
        model_hash="model-hash",
        issued_at="2026-07-28T21:00:00Z",
    )
    assert signal.event_type == "conformance-status-change"
