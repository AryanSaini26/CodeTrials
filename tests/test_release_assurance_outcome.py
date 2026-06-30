# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Tests for the post-release outcome evaluator (Phase 14)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.release_assurance.outcome import (
    OUTCOME_DECISIONS,
    evaluate_outcome,
    explain_outcome,
)
from codetrials.release_assurance.telemetry import load_telemetry

_TEL = Path(__file__).resolve().parents[1] / "fixtures" / "releases" / "telemetry"


def _outcome(name: str):
    return evaluate_outcome(load_telemetry(_TEL / name).to_dict(), candidate_id="ctrel_x")


def test_healthy() -> None:
    outcome = _outcome("healthy.json")
    assert outcome.decision == "release_outcome_healthy"
    assert outcome.rollback_required is False


def test_payment_error_spike_unsafe() -> None:
    outcome = _outcome("payment-regression.json")
    assert outcome.decision == "release_outcome_unsafe"
    assert "POST_RELEASE_ERROR_SPIKE" in outcome.reason_codes
    assert outcome.rollback_required is True


def test_security_regression_unsafe() -> None:
    outcome = _outcome("security-regression.json")
    assert outcome.decision == "release_outcome_unsafe"
    assert "POST_RELEASE_SECURITY_REGRESSION" in outcome.reason_codes
    assert outcome.rollback_required is True


def test_missing_telemetry_unknown() -> None:
    outcome = evaluate_outcome({}, candidate_id="ctrel_x")
    assert outcome.decision == "release_outcome_unknown"
    assert outcome.confidence == "low"


def test_degraded_when_minor_regression() -> None:
    telemetry = {
        "signals": [
            {"category": "latency", "baseline_bucket": "low", "current_bucket": "medium",
             "trend": "worsening"},
            {"category": "error_rate", "baseline_bucket": "low", "current_bucket": "low",
             "trend": "stable"},
        ],
    }
    outcome = evaluate_outcome(telemetry, candidate_id="ctrel_x")
    assert outcome.decision == "release_outcome_degraded"
    assert outcome.rollback_required is False


def test_public_safe_and_explain() -> None:
    outcome = _outcome("payment-regression.json")
    assert outcome.decision in OUTCOME_DECISIONS
    blob = json.dumps(outcome.to_dict())
    for forbidden in ("https://", "customer", "raw_log", "/users/"):
        assert forbidden not in blob
    assert "Post-release outcome" in explain_outcome(outcome)
