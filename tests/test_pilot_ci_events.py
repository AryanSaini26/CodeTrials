from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.pilot.ci_events import connect_fixture, normalize_events, render_report

FIXTURE = Path(__file__).parents[1] / "fixtures/pilot/ci/workflow-runs.json"
FORBIDDEN_OUTPUT = (
    ".github/workflows/ci.yml",
    "raw logs",
    "Jane Doe",
    "jane-dev",
    "codex-agent",
)


def _assert_public_safe(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    for forbidden in FORBIDDEN_OUTPUT:
        assert forbidden not in text


def test_ci_fixture_connects_normalizes_and_reports(tmp_path: Path) -> None:
    events_path = tmp_path / "ci-events.json"
    normalized_path = tmp_path / "ci-normalized.json"
    report_path = tmp_path / "pilot-ci-events.html"

    store = connect_fixture(FIXTURE, events_path)
    normalized = normalize_events(events_path, normalized_path)
    html = render_report(normalized_path, report_path)

    assert store["event_count"] == 4
    assert normalized["failure_count"] == 1
    assert normalized["suspicious_ci_suppression_count"] == 1
    assert "Suspicious CI/test suppression" in html
    _assert_public_safe(events_path)
    _assert_public_safe(normalized_path)
    _assert_public_safe(report_path)


def test_ci_fixture_represents_success_failure_and_suspicious_events(tmp_path: Path) -> None:
    store = connect_fixture(FIXTURE, tmp_path / "ci-events.json")
    events = cast(list[dict[str, object]], store["events"])

    assert any(event["status"] == "success" for event in events)
    assert any(event["status"] == "failure" for event in events)
    suspicious = [event for event in events if event["suspicious_ci_suppression"] is True]
    assert suspicious
    reasons = cast(list[str], suspicious[0]["suspicion_reasons"])
    assert "required_checks_suppressed" in reasons
    assert all("run_hash" in event for event in events)


def test_ci_fixture_rejects_malformed_events(tmp_path: Path) -> None:
    fixture = tmp_path / "bad.json"
    fixture.write_text(json.dumps({"events": ["not-an-object"]}), encoding="utf-8")

    with pytest.raises(ValueError, match="malformed"):
        connect_fixture(fixture, tmp_path / "ci-events.json")


def test_ci_fixture_rejects_unsupported_events(tmp_path: Path) -> None:
    fixture = tmp_path / "unknown.json"
    fixture.write_text(
        json.dumps({"events": [{"event_type": "deployment_log", "conclusion": "success"}]}),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="unsupported"):
        connect_fixture(fixture, tmp_path / "ci-events.json")


def test_ci_fixture_rejects_secret_like_content(tmp_path: Path) -> None:
    fixture = tmp_path / "secret.json"
    fixture.write_text(
        json.dumps(
            {
                "events": [
                    {
                        "event_type": "workflow_run",
                        "conclusion": "success",
                        "log_excerpt": "TOKEN=super-secret-value",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="secret-like"):
        connect_fixture(fixture, tmp_path / "ci-events.json")


def test_pilot_ci_cli_connect_normalize_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = CliRunner()
    monkeypatch.chdir(tmp_path)

    connect = runner.invoke(
        app,
        [
            "pilot",
            "ci",
            "github-actions",
            "connect-fixture",
            "--from",
            str(FIXTURE),
            "--out",
            "ci-events.json",
        ],
    )
    assert connect.exit_code == 0, connect.output

    normalize = runner.invoke(
        app,
        ["pilot", "ci", "github-actions", "normalize", "--out", "ci-normalized.json"],
    )
    assert normalize.exit_code == 0, normalize.output

    report = runner.invoke(
        app,
        ["pilot", "ci", "github-actions", "report", "--out", "pilot-ci-events.html"],
    )
    assert report.exit_code == 0, report.output
    _assert_public_safe(tmp_path / "ci-events.json")
    _assert_public_safe(tmp_path / "ci-normalized.json")
    _assert_public_safe(tmp_path / "pilot-ci-events.html")
