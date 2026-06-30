from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident import (
    INCIDENT_LATEST_FILES,
    INCIDENT_RECORD_DIRS,
    clean_layout,
    incident_base_dir,
    incident_latest_dir,
    init_layout,
    is_initialized,
    status_summary,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_incident_init_creates_storage_layout(tmp_path: Path) -> None:
    assert not is_initialized(tmp_path)
    base = init_layout(tmp_path)
    assert base == tmp_path / ".codetrials" / "incidents"
    assert is_initialized(tmp_path)
    assert incident_latest_dir(tmp_path).is_dir()
    assert (incident_latest_dir(tmp_path) / "reports").is_dir()
    for directory in INCIDENT_RECORD_DIRS:
        assert (base / directory).is_dir()


def test_incident_status_summary_reports_latest_files_and_records(tmp_path: Path) -> None:
    init_layout(tmp_path)
    (incident_latest_dir(tmp_path) / "incident.json").write_text("{}", encoding="utf-8")
    (incident_base_dir(tmp_path) / "incidents" / "ctinc_1.json").write_text(
        "{}", encoding="utf-8"
    )
    summary = status_summary(tmp_path)
    assert summary["initialized"] is True
    assert summary["incident.json"] is True
    assert summary["timeline.json"] is False
    assert summary["incidents"] == 1
    for name in INCIDENT_LATEST_FILES:
        assert name in summary


def test_incident_clean_is_dry_run_by_default(tmp_path: Path) -> None:
    init_layout(tmp_path)
    result = clean_layout(tmp_path)
    assert result.deleted is False
    assert incident_base_dir(tmp_path).exists()
    assert {target.name for target in result.targets} >= {"latest", "incidents"}


def test_incident_clean_requires_confirm_for_deletion(tmp_path: Path) -> None:
    init_layout(tmp_path)
    result = clean_layout(tmp_path, confirm=True)
    assert result.deleted is True
    assert not incident_base_dir(tmp_path).exists()


def test_incident_cli_init_status_and_clean(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    help_result = runner.invoke(app, ["incident", "--help"])
    init_result = runner.invoke(app, ["incident", "init"])
    status_result = runner.invoke(app, ["incident", "status"])
    dry_run = runner.invoke(app, ["incident", "clean", "--dry-run"])

    assert help_result.exit_code == 0
    assert "AI Change Incident Forensics" in help_result.output
    assert init_result.exit_code == 0
    assert status_result.exit_code == 0
    assert "incident.json" in status_result.output
    assert dry_run.exit_code == 0
    assert "Dry run only" in dry_run.output
    assert incident_base_dir(root).exists()
    confirmed = runner.invoke(app, ["incident", "clean", "--confirm"])
    assert confirmed.exit_code == 0
    assert not incident_base_dir(root).exists()
