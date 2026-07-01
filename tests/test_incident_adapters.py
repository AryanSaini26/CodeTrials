from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident import (
    IncidentAdapterError,
    incident_base_dir,
    ingest_incident_file,
    list_adapters,
)
from codetrials.incident.adapters import doctor
from tests.git_helpers import create_repository

runner = CliRunner()
FIXTURES = Path(__file__).parents[1] / "fixtures" / "incidents"


def test_incident_adapter_registry_and_doctor(monkeypatch: pytest.MonkeyPatch) -> None:
    for env in (
        "PROMETHEUS_URL",
        "DATADOG_API_KEY",
        "SENTRY_AUTH_TOKEN",
        "PAGERDUTY_API_TOKEN",
        "ROOTLY_API_TOKEN",
        "INCIDENT_IO_API_TOKEN",
        "GITHUB_TOKEN",
    ):
        monkeypatch.delenv(env, raising=False)
    adapters = list_adapters()
    assert "fixture" in adapters
    assert "custom_json" in adapters
    assert "prometheus_alert" in adapters
    statuses = {status.adapter: status for status in doctor()}
    assert statuses["prometheus_alert"].mode == "fixture"
    assert "fixture import is available" in statuses["datadog_event"].detail


@pytest.mark.parametrize(
    ("adapter", "fixture", "source", "category"),
    (
        (
            "fixture",
            "payment-error-spike-after-ai-release.json",
            "fixture",
            "payment_failure_rate",
        ),
        ("custom-json", "custom-json-signal.json", "custom", "latency"),
        ("prometheus-alert", "prometheus-alert.json", "prometheus", "payment_failure_rate"),
        ("datadog-event", "datadog-event.json", "datadog", "latency"),
        ("sentry-issue", "sentry-issue.json", "sentry", "auth_failure_rate"),
        ("pagerduty-incident", "pagerduty-incident.json", "pagerduty", "payment_failure_rate"),
        ("rootly-incident", "rootly-incident.json", "rootly", "latency"),
        ("incident-io-incident", "incident-io-incident.json", "incident_io", "auth_failure_rate"),
        ("github-actions-failure", "github-actions-failure.json", "github_actions", "error_rate"),
    ),
)
def test_incident_fixture_adapters_import(
    adapter: str, fixture: str, source: str, category: str
) -> None:
    signal = ingest_incident_file(adapter, FIXTURES / fixture)
    assert signal.source == source
    assert category in signal.signal_categories
    assert signal.incident_id.startswith("ctinc_")
    assert signal.public_safe_summary
    blob = json.dumps(signal.to_dict())
    for forbidden in ("token=", "password", "customer email", "raw logs"):
        assert forbidden not in blob.lower()


def test_incident_adapter_rejects_unknown_and_missing_file(tmp_path: Path) -> None:
    with pytest.raises(IncidentAdapterError, match="unknown incident adapter"):
        ingest_incident_file("nope", FIXTURES / "prometheus-alert.json")
    with pytest.raises(IncidentAdapterError, match="no such incident fixture"):
        ingest_incident_file("fixture", tmp_path / "missing.json")


def test_incident_ingest_cli_and_adapter_commands(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    out = tmp_path / "incident-out"

    list_result = runner.invoke(app, ["incident", "adapters", "list"])
    doctor_result = runner.invoke(app, ["incident", "adapters", "doctor"])
    ingest_result = runner.invoke(
        app,
        [
            "incident",
            "ingest",
            "--from",
            "prometheus-alert",
            str(FIXTURES / "prometheus-alert.json"),
            "--out",
            str(out),
        ],
    )

    assert list_result.exit_code == 0
    assert "prometheus_alert" in list_result.output
    assert doctor_result.exit_code == 0
    assert "fixture import is available" in doctor_result.output
    assert ingest_result.exit_code == 0
    assert "Incident ingested" in ingest_result.output
    saved = (
        incident_base_dir(root)
        / "incidents"
        / "ctinc_prometheus_alert_prom_payment_errors.json"
    )
    assert saved.is_file()
    assert (out / "incident.json").is_file()
