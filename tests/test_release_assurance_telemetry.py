"""Tests for the post-release telemetry model (Phase 13)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.release_assurance.telemetry import (
    load_telemetry,
    parse_telemetry,
    summarize_telemetry,
    validate_telemetry,
)

_TEL = Path(__file__).resolve().parents[1] / "fixtures" / "releases" / "telemetry"


def test_payment_regression_detected() -> None:
    summary = load_telemetry(_TEL / "payment-regression.json")
    assert "payment_failure_rate" in summary.regressed_categories()
    assert summary.worst_bucket() == "critical"


def test_healthy_no_regression() -> None:
    summary = load_telemetry(_TEL / "healthy.json")
    assert summary.regressed_categories() == ()
    assert summary.worst_bucket() in ("low", "medium")


def test_security_regression() -> None:
    summary = load_telemetry(_TEL / "security-regression.json")
    assert "security_validation_regression" in summary.regressed_categories()


def test_validation_clean() -> None:
    for name in ("payment-regression.json", "healthy.json", "security-regression.json"):
        assert validate_telemetry(load_telemetry(_TEL / name)) == []


def test_invalid_category_detected() -> None:
    summary = parse_telemetry({
        "source": "fixture", "window": "15m",
        "signals": [{"category": "made_up", "baseline_bucket": "low",
                     "current_bucket": "high", "trend": "worsening"}],
    })
    assert any("invalid signal category" in p for p in validate_telemetry(summary))


def test_public_safe_and_summary() -> None:
    summary = load_telemetry(_TEL / "payment-regression.json")
    blob = json.dumps(summary.to_dict())
    for forbidden in ("https://", "customer", "user_id", "raw_log"):
        assert forbidden not in blob
    assert "Telemetry summary" in summarize_telemetry(summary)
