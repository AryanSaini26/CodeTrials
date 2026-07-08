from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.pilot.schedule import (
    build_schedule,
    github_actions_workflow,
    is_valid_schedule,
    load_schedule,
    validate_schedule,
    write_github_actions_workflow,
    write_schedule,
)


def test_pilot_schedule_supports_hourly_daily_weekly() -> None:
    expected_crons = {
        "hourly": "0 * * * *",
        "daily": "0 6 * * *",
        "weekly": "0 6 * * 1",
    }
    for cadence, cron in expected_crons.items():
        schedule = build_schedule(cadence)
        assert schedule["kind"] == "pilot_schedule"
        assert schedule["cadence"] == cadence
        assert schedule["cron"] == cron
        assert schedule["execution"] == "external_ci_only"
        assert "does not run a background scheduler" in str(schedule["note"])
        assert is_valid_schedule(schedule)


def test_pilot_schedule_rejects_invalid_configs() -> None:
    ok, errors = validate_schedule({
        "schema_version": "9",
        "kind": "pilot_schedule",
        "cadence": "minutely",
        "execution": "background_daemon",
    })

    assert not ok
    assert "schema_version must be 1.0" in errors
    assert "cadence must be one of hourly, daily, weekly" in errors
    assert "execution must be external_ci_only" in errors
    assert "schedule must not claim background execution" in errors


def test_pilot_schedule_write_load_and_workflow(tmp_path: Path) -> None:
    out = tmp_path / "pilot-schedule.json"
    schedule = write_schedule("hourly", out)

    assert load_schedule(out) == schedule
    workflow = github_actions_workflow(schedule)
    assert "cron: \"0 * * * *\"" in workflow
    assert "CodeTrials does not run background jobs" in workflow
    assert "uv run codetrials pilot proof latest" in workflow
    assert "actions/upload-artifact@v4" in workflow

    workflow_path = write_github_actions_workflow(
        build_schedule("weekly"),
        tmp_path / ".github" / "workflows" / "codetrials-pilot.yml",
    )
    assert workflow_path.is_file()
    assert "cron: \"0 6 * * 1\"" in workflow_path.read_text(encoding="utf-8")


def test_pilot_schedule_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()

    created = runner.invoke(
        app,
        ["pilot", "schedule", "create", "--cadence", "daily", "--out", "pilot-schedule.json"],
    )
    assert created.exit_code == 0, created.output
    assert "No background execution" in created.output
    payload = json.loads((tmp_path / "pilot-schedule.json").read_text(encoding="utf-8"))
    assert payload["cadence"] == "daily"

    valid = runner.invoke(app, ["pilot", "schedule", "validate", "pilot-schedule.json"])
    assert valid.exit_code == 0, valid.output
    assert "valid" in valid.output

    workflow = runner.invoke(
        app,
        [
            "pilot",
            "schedule",
            "github-actions-template",
            "--cadence",
            "weekly",
            "--out",
            ".github/workflows/codetrials-pilot.yml",
        ],
    )
    assert workflow.exit_code == 0, workflow.output
    assert (tmp_path / ".github/workflows/codetrials-pilot.yml").is_file()

    invalid = runner.invoke(app, ["pilot", "schedule", "create", "--cadence", "yearly"])
    assert invalid.exit_code == 2
