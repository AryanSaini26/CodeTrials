# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 2: console CLI group and configuration."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.console.config import default_config, parse_config, validate_config
from tests.git_helpers import create_repository

runner = CliRunner()


def test_console_help_lists_commands() -> None:
    result = runner.invoke(app, ["console", "--help"])
    assert result.exit_code == 0
    for cmd in ("init", "status", "doctor", "clean", "reasons", "config"):
        assert cmd in result.stdout


def test_console_init_status_doctor(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    assert runner.invoke(app, ["console", "init"]).exit_code == 0
    assert (root / ".codetrials" / "console" / "latest").is_dir()
    assert runner.invoke(app, ["console", "status"]).exit_code == 0
    assert "state:" in runner.invoke(app, ["console", "doctor"]).stdout


def test_console_clean_confirm_gated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    runner.invoke(app, ["console", "init"])
    assert "Dry run" in runner.invoke(app, ["console", "clean"]).stdout
    assert (root / ".codetrials" / "console").is_dir()
    runner.invoke(app, ["console", "clean", "--confirm", "--no-dry-run"])
    assert not (root / ".codetrials" / "console").is_dir()


def test_config_generate_and_validate() -> None:
    text = default_config()
    ok, errors = validate_config(text)
    assert ok, errors
    settings = parse_config(text)
    assert settings["privacy_profile"] == "source_free"
    assert "sensor" in settings["enabled_sources"]


def test_config_rejects_invalid() -> None:
    assert not validate_config("not: [valid")[0]
    assert not validate_config('version: "9.9"\nsources: {}\nprivacy: {}\ndisplay: {}')[0]
    bad = 'version: "1.0"\nsources: {sensor: enabled}\nprivacy: {profile: source_free}\n' \
          'display: {show_only_public_safe_fields: false}'
    ok, errors = validate_config(bad)
    assert not ok
    assert any("public_safe" in e for e in errors)


def test_config_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    runner.invoke(app, ["console", "init"])
    out = runner.invoke(app, ["console", "config", "init", "--out", "c.yaml"])
    assert out.exit_code == 0
    assert runner.invoke(app, ["console", "config", "validate", "c.yaml"]).exit_code == 0
    assert runner.invoke(app, ["console", "config", "show"]).exit_code == 0
