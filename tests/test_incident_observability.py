from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident import (
    IncidentSignal,
    correlate_observability,
    incident_base_dir,
    ingest_incident_file,
    save_incident_signal,
)
from tests.git_helpers import create_repository

runner = CliRunner()
FIXTURES = Path(__file__).parents[1] / "fixtures" / "incidents"


def _payment_signal() -> IncidentSignal:
    return ingest_incident_file("fixture", FIXTURES / "payment-error-spike-after-ai-release.json")


def test_custom_json_observability_correlation_works() -> None:
    signal = _payment_signal()

    correlation = correlate_observability(
        signal,
        {
            "custom_json": {
                "service": "payments",
                "category": "payment_failure_rate",
                "severity": "critical",
                "status": "open",
            }
        },
    )

    assert correlation.status == "correlated"
    assert correlation.matches[0].provider == "custom_json"
    assert correlation.matches[0].matched
    assert "SIGNAL_CATEGORY_OVERLAP" in correlation.matches[0].reason_codes


def test_provider_like_observability_fixtures_correlate() -> None:
    signal = _payment_signal()

    correlation = correlate_observability(
        signal,
        {
            "sentry": {
                "title": "payment failure issue",
                "service": "payments",
                "level": "critical",
                "category": "payment_failure_rate",
            },
            "prometheus": {
                "alertname": "PaymentFailureRateHigh",
                "labels": {
                    "service": "payments",
                    "severity": "critical",
                    "status": "firing",
                },
                "metric": "payment_failure_rate",
            },
            "datadog": {
                "title": "payment failure event",
                "service": "payments",
                "severity": "critical",
                "metric": "payment_failure_rate",
            },
        },
    )

    matches = {match.provider: match for match in correlation.matches}
    assert matches["sentry"].matched
    assert matches["prometheus"].matched
    assert matches["datadog"].matched


def test_observability_artifact_excludes_provider_bodies() -> None:
    signal = _payment_signal()

    correlation = correlate_observability(
        signal,
        {
            "sentry": {
                "title": "stack trace token=secret payment failure",
                "service": "payments",
                "level": "critical",
                "category": "payment_failure_rate",
                "stacktrace": "Stack trace frame with customer email jane@example.com",
            },
            "datadog": {
                "title": "raw logs payment failure password=hunter2",
                "service": "payments",
                "severity": "critical",
                "metric": "payment_failure_rate",
                "logs": ["raw logs include token=super-secret"],
            },
        },
    )

    blob = json.dumps(correlation.to_dict()).lower()
    assert "stack trace" not in blob
    assert "raw logs" not in blob
    assert "hunter2" not in blob
    assert "super-secret" not in blob
    assert "jane@example.com" not in blob


def test_incident_observability_cli_correlate_and_explain(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    signal = _payment_signal()
    save_incident_signal(root, signal)
    out = tmp_path / "observability-correlation.json"

    correlate_result = runner.invoke(
        app,
        ["incident", "observability", "correlate", "latest", "--out", str(out)],
    )
    explain_result = runner.invoke(app, ["incident", "observability", "explain", "latest"])

    assert correlate_result.exit_code == 0
    assert "observability correlation" in correlate_result.output
    assert out.is_file()
    latest = incident_base_dir(root) / "latest" / "observability-correlation.json"
    assert latest.is_file()
    assert explain_result.exit_code == 0
    assert "Matched providers" in explain_result.output
