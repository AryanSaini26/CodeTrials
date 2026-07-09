# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 2: sensor CLI group and storage (init/status/doctor/clean/reasons)."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from tests.git_helpers import create_repository

runner = CliRunner()


def test_sensor_help_lists_commands() -> None:
    result = runner.invoke(app, ["sensor", "--help"])
    assert result.exit_code == 0
    for cmd in ("init", "status", "doctor", "clean", "reasons"):
        assert cmd in result.stdout


def test_sensor_init_status_doctor(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    init = runner.invoke(app, ["sensor", "init"])
    assert init.exit_code == 0
    assert (root / ".codetrials" / "sensor" / "latest").is_dir()

    status = runner.invoke(app, ["sensor", "status"])
    assert status.exit_code == 0
    assert "Sensor Runtime status" in status.stdout

    doctor = runner.invoke(app, ["sensor", "doctor"])
    assert doctor.exit_code == 0
    assert "state:" in doctor.stdout


def test_sensor_clean_is_dry_run_by_default(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    runner.invoke(app, ["sensor", "init"])

    dry = runner.invoke(app, ["sensor", "clean"])
    assert dry.exit_code == 0
    assert "Dry run" in dry.stdout
    assert (root / ".codetrials" / "sensor").is_dir()

    confirmed = runner.invoke(app, ["sensor", "clean", "--confirm", "--no-dry-run"])
    assert confirmed.exit_code == 0
    assert not (root / ".codetrials" / "sensor").is_dir()


def test_sensor_reasons(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    result = runner.invoke(app, ["sensor", "reasons"])
    assert result.exit_code == 0
    assert "SENSOR_EVENT_REJECTED_PRIVACY" in result.stdout
