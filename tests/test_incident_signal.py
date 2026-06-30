from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident import (
    IncidentSignalError,
    incident_base_dir,
    load_incident_signal,
    load_incident_signal_file,
    validate_incident_signal,
)
from tests.git_helpers import create_repository

runner = CliRunner()
FIXTURES = Path(__file__).parents[1] / "fixtures" / "incidents"


@pytest.mark.parametrize(
    ("name", "expected_status", "expected_severity"),
    (
        ("healthy-signal.json", "resolved", "low"),
        ("degraded-payment-signal.json", "investigating", "medium"),
        ("critical-auth-signal.json", "open", "critical"),
        ("unknown-signal.json", "unknown", "low"),
    ),
)
def test_incident_signal_fixtures_validate(
    name: str, expected_status: str, expected_severity: str
) -> None:
    signal = load_incident_signal_file(FIXTURES / name)
    assert signal.schema_version == "1.0"
    assert signal.status == expected_status
    assert signal.severity == expected_severity
    assert signal.signal_categories
    assert "raw logs" not in signal.public_safe_summary.lower()


def test_incident_signal_rejects_invalid_status_severity_and_categories() -> None:
    payload = json.loads((FIXTURES / "healthy-signal.json").read_text(encoding="utf-8"))
    payload["status"] = "triaged"
    with pytest.raises(IncidentSignalError, match="status"):
        validate_incident_signal(payload)

    payload = json.loads((FIXTURES / "healthy-signal.json").read_text(encoding="utf-8"))
    payload["severity"] = "sev0"
    with pytest.raises(IncidentSignalError, match="severity"):
        validate_incident_signal(payload)

    payload = json.loads((FIXTURES / "healthy-signal.json").read_text(encoding="utf-8"))
    payload["signal_categories"] = ["memory_pressure"]
    with pytest.raises(IncidentSignalError, match="unknown signal_categories"):
        validate_incident_signal(payload)


def test_incident_signal_public_summary_redacts_secrets_and_rejects_private_data() -> None:
    payload = json.loads((FIXTURES / "degraded-payment-signal.json").read_text(encoding="utf-8"))
    secret = "AKIAABCDEFGHIJKLMNOP"
    payload["public_safe_summary"] = (
        f"Payment failures rose after deployment. Key observed: {secret}"
    )
    signal = validate_incident_signal(payload)
    rendered = json.dumps(signal.to_dict())
    assert secret not in rendered
    assert "[REDACTED:aws_access_key]" in rendered

    payload = json.loads((FIXTURES / "degraded-payment-signal.json").read_text(encoding="utf-8"))
    payload["public_safe_summary"] = "Raw logs include customer emails and payment data."
    with pytest.raises(IncidentSignalError, match="public_safe_summary"):
        validate_incident_signal(payload)


def test_incident_signals_cli_validate_show_and_export(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    fixture = FIXTURES / "critical-auth-signal.json"
    out = tmp_path / "exported.json"

    validate_result = runner.invoke(app, ["incident", "signals", "validate", str(fixture)])
    show_result = runner.invoke(app, ["incident", "signals", "show", "ctinc_critical_auth"])
    latest_result = runner.invoke(app, ["incident", "signals", "show", "latest"])
    export_result = runner.invoke(
        app,
        ["incident", "signals", "export", "ctinc_critical_auth", "--out", str(out)],
    )

    assert validate_result.exit_code == 0
    assert "Incident signal is valid" in validate_result.output
    assert (incident_base_dir(root) / "incidents" / "ctinc_critical_auth.json").is_file()
    assert show_result.exit_code == 0
    assert "critical" in show_result.output
    assert "auth_failure_rate" in show_result.output
    assert latest_result.exit_code == 0
    assert export_result.exit_code == 0
    assert out.is_file()
    saved = load_incident_signal(root, "ctinc_critical_auth")
    exported = json.loads(out.read_text(encoding="utf-8"))
    assert exported["incident_id"] == saved.incident_id
    assert exported["public_safe_summary"] == saved.public_safe_summary
