# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.0 Launch Kit storage and CLI smoke tests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.launch.runtime_store import (
    LAUNCH_LATEST_FILES,
    clean,
    doctor,
    init_launch_layout,
    is_initialized,
    launch_latest,
    status_summary,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_launch_runtime_store_init_status_doctor_clean(tmp_path: Path) -> None:
    latest = init_launch_layout(tmp_path)

    assert latest == launch_latest(tmp_path)
    assert is_initialized(tmp_path)
    for name in LAUNCH_LATEST_FILES:
        assert (latest / name).is_file(), name
    assert (latest / "reports").is_dir()
    assert (latest / "outreach").is_dir()
    assert (latest / "launch-security-review-package").is_dir()
    assert status_summary(tmp_path)["launch_config"] == "yes"

    result = doctor(tmp_path)
    assert result["state"] == "launch_ready"
    assert json.dumps(result)
    assert clean(tmp_path) == [str(tmp_path / ".codetrials" / "launch")]
    assert is_initialized(tmp_path)
    clean(tmp_path, confirm=True)
    assert not (tmp_path / ".codetrials" / "launch").exists()


def test_launch_runtime_doctor_reports_missing_layout(tmp_path: Path) -> None:
    result = doctor(tmp_path)

    assert result["state"] == "launch_config_invalid"
    assert "launch layout" in cast(list[str], result["blocking"])


def test_launch_cli_init_status_doctor_clean(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    help_result = runner.invoke(app, ["launch", "--help"])
    assert help_result.exit_code == 0
    for command in ("init", "status", "doctor", "clean"):
        assert command in help_result.stdout

    init = runner.invoke(app, ["launch", "init", "--out", ".codetrials/launch/latest"])
    assert init.exit_code == 0, init.output
    assert (root / ".codetrials" / "launch" / "latest" / "launch-config.yaml").is_file()

    status = runner.invoke(app, ["launch", "status"])
    assert status.exit_code == 0, status.output
    assert "CodeTrials Launch Kit status" in status.output

    doctor_result = runner.invoke(app, ["launch", "doctor", "--out", "launch-doctor.json"])
    assert doctor_result.exit_code == 0, doctor_result.output
    assert "state: launch_ready" in doctor_result.output
    payload = json.loads((root / "launch-doctor.json").read_text(encoding="utf-8"))
    assert payload["state"] == "launch_ready"

    dry_run = runner.invoke(app, ["launch", "clean"])
    assert dry_run.exit_code == 0, dry_run.output
    assert "Dry run" in dry_run.output
    assert (root / ".codetrials" / "launch").is_dir()

    clean_result = runner.invoke(app, ["launch", "clean", "--confirm", "--no-dry-run"])
    assert clean_result.exit_code == 0, clean_result.output
    assert not (root / ".codetrials" / "launch").exists()
