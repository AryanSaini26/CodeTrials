"""Tests for the change failure-mode classifier (Phase 21)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.release_assurance.failure import (
    FAILURE_CATEGORIES,
    classify_failure,
    explain_failure,
    failure_report_html,
)
from codetrials.release_assurance.outcome import evaluate_outcome
from codetrials.release_assurance.telemetry import load_telemetry

_TEL = Path(__file__).resolve().parents[1] / "fixtures" / "releases" / "telemetry"


def _classify(name: str, evidence: dict[str, object] | None = None):
    telemetry = load_telemetry(_TEL / name).to_dict()
    outcome = evaluate_outcome(telemetry, candidate_id="ctrel_x").to_dict()
    return classify_failure(outcome, telemetry, evidence or {"missing": []})


def test_payment_regression_classified() -> None:
    result = _classify("payment-regression.json")
    assert result.primary_category in ("payment_regression", "error_rate_regression")
    assert "payment_regression" in result.categories


def test_security_regression_validation_gap() -> None:
    result = _classify("security-regression.json")
    assert "validation_gap" in result.categories


def test_healthy_is_unknown() -> None:
    result = _classify("healthy.json")
    assert result.primary_category == "unknown"
    assert result.confidence == "low"


def test_missing_validation_proof_adds_gap() -> None:
    result = _classify("payment-regression.json", evidence={"missing": ["validation_proof"]})
    assert "validation_gap" in result.categories


def test_categories_in_registry() -> None:
    result = _classify("payment-regression.json")
    for category in result.categories:
        assert category in FAILURE_CATEGORIES


def test_report_and_public_safe() -> None:
    result = _classify("payment-regression.json")
    blob = json.dumps(result.to_dict())
    for forbidden in ("https://", "customer", "/users/", "raw_log"):
        assert forbidden not in blob
    assert "Change failure classification" in explain_failure(result)
    assert "failure report" in failure_report_html(result)
