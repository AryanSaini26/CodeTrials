from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident import (
    INCIDENT_PROVIDERS,
    doctor_providers,
    provider_fixture,
    write_provider_fixture,
)

runner = CliRunner()


@pytest.mark.parametrize("provider", INCIDENT_PROVIDERS)
def test_incident_provider_fixture_outputs_public_signal(provider: str) -> None:
    signal = provider_fixture(provider)

    assert signal.incident_id.startswith("ctinc_")
    assert signal.source in {
        "pagerduty",
        "rootly",
        "incident_io",
        "opsgenie",
        "slack",
        "jira",
        "linear",
        "github_issues",
        "custom",
    }
    assert signal.public_safe_summary
    lowered = signal.public_safe_summary.lower()
    assert "raw logs" not in lowered
    assert "stack trace" not in lowered


def test_incident_provider_doctor_reports_fixture_mode(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("PAGERDUTY_API_TOKEN", raising=False)

    statuses = doctor_providers()

    assert {status.provider for status in statuses} == set(INCIDENT_PROVIDERS)
    assert all(status.fixture_available for status in statuses)
    assert all(not status.live_available for status in statuses)
    assert any("no PAGERDUTY_API_TOKEN set" in status.detail for status in statuses)


def test_incident_provider_fixture_write(tmp_path: Path) -> None:
    out = tmp_path / "pagerduty-incident.json"

    path = write_provider_fixture("pagerduty", out)
    payload = json.loads(path.read_text(encoding="utf-8"))

    assert payload["source"] == "pagerduty"
    assert payload["signal_categories"]


def test_incident_providers_cli(tmp_path: Path) -> None:
    out = tmp_path / "pagerduty-incident.json"

    listed = runner.invoke(app, ["incident", "providers", "list"])
    doctor = runner.invoke(app, ["incident", "providers", "doctor"])
    fixture = runner.invoke(
        app,
        ["incident", "providers", "fixture", "pagerduty", "--out", str(out)],
    )
    missing = runner.invoke(
        app,
        ["incident", "providers", "fixture", "unknown", "--out", str(out)],
    )

    assert listed.exit_code == 0
    assert "pagerduty" in listed.output
    assert doctor.exit_code == 0
    assert "fixture" in doctor.output.lower()
    assert fixture.exit_code == 0
    assert out.is_file()
    assert missing.exit_code == 2
