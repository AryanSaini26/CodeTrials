from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident import (
    build_incident_impact,
    classify_incident_failure,
    incident_latest_dir,
    load_incident_signal_file,
    save_failure_classification,
    save_incident_signal,
)
from tests.git_helpers import create_repository

runner = CliRunner()
INCIDENTS = Path(__file__).parents[1] / "fixtures" / "incidents"


def test_impact_buckets_low_high_and_critical() -> None:
    low = load_incident_signal_file(INCIDENTS / "healthy-signal.json")
    low_impact = build_incident_impact(low)
    assert low_impact.severity_bucket == "low"
    assert low_impact.duration_bucket == "0_15m"
    assert low_impact.customer_impact_bucket == "low"
    assert low_impact.revenue_impact_bucket == "none_observed"

    high = load_incident_signal_file(INCIDENTS / "payment-error-spike-after-ai-release.json")
    high_classification = classify_incident_failure(high)
    high_impact = build_incident_impact(high, classification=high_classification)
    assert high_impact.severity_bucket == "high"
    assert high_impact.user_visible == "yes"
    assert high_impact.route_category == "payment"
    assert high_impact.error_rate_bucket == "high"
    assert high_impact.revenue_impact_bucket == "high"

    critical = load_incident_signal_file(INCIDENTS / "critical-auth-signal.json")
    critical_classification = classify_incident_failure(critical)
    critical_impact = build_incident_impact(critical, classification=critical_classification)
    assert critical_impact.severity_bucket == "critical"
    assert critical_impact.route_category == "auth"
    assert critical_impact.security_impact_bucket == "high"
    assert critical_impact.data_impact_bucket == "unknown"


def test_impact_output_uses_buckets_only() -> None:
    signal = load_incident_signal_file(INCIDENTS / "payment-error-spike-after-ai-release.json")
    impact = build_incident_impact(signal, classification=classify_incident_failure(signal))
    payload = json.dumps(impact.to_dict())

    assert "Payment error rates spiked" not in payload
    assert "fixture://incidents" not in payload
    assert "payment-data" not in payload
    for dimension in (
        "user_visible",
        "duration_bucket",
        "service_category",
        "route_category",
        "error_rate_bucket",
        "latency_bucket",
        "security_impact_bucket",
        "data_impact_bucket",
        "revenue_impact_bucket",
        "compliance_impact_bucket",
        "customer_impact_bucket",
    ):
        assert dimension in impact.to_dict()


def test_incident_impact_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    signal = load_incident_signal_file(INCIDENTS / "payment-error-spike-after-ai-release.json")
    classification = classify_incident_failure(signal)
    save_incident_signal(root, signal)
    save_failure_classification(root, classification)
    out = tmp_path / "impact.json"

    result = runner.invoke(app, ["incident", "impact", "latest", "--out", str(out)])
    explain = runner.invoke(app, ["incident", "impact", "explain", "latest"])

    assert result.exit_code == 0
    assert "high" in result.output
    assert explain.exit_code == 0
    assert "Incident impact" in explain.output
    payload = json.loads((incident_latest_dir(root) / "impact.json").read_text())
    assert payload["route_category"] == "payment"
    assert payload["customer_impact_bucket"] == "high"
    assert out.is_file()
