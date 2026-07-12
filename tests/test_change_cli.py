# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 2: change CLI group and storage."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from tests.git_helpers import create_repository

runner = CliRunner()


def test_change_help_lists_commands() -> None:
    result = runner.invoke(app, ["change", "--help"])
    assert result.exit_code == 0
    for cmd in ("init", "status", "doctor", "clean", "reasons"):
        assert cmd in result.stdout


def test_change_init_status_doctor(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    assert runner.invoke(app, ["change", "init"]).exit_code == 0
    assert (root / ".codetrials" / "change" / "latest").is_dir()
    assert runner.invoke(app, ["change", "status"]).exit_code == 0
    assert "state:" in runner.invoke(app, ["change", "doctor"]).stdout


def test_change_clean_confirm_gated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    runner.invoke(app, ["change", "init"])
    assert "Dry run" in runner.invoke(app, ["change", "clean"]).stdout
    assert (root / ".codetrials" / "change").is_dir()
    runner.invoke(app, ["change", "clean", "--confirm", "--no-dry-run"])
    assert not (root / ".codetrials" / "change").is_dir()


def test_change_reasons(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    result = runner.invoke(app, ["change", "reasons"])
    assert result.exit_code == 0
    assert "CHANGE_PROOF_INVALID" in result.stdout
    assert "approve_with_evidence" in result.stdout
