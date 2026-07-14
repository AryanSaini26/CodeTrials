# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 2: identity CLI group, storage, and config."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.identity.config import default_config, parse_config, validate_config
from tests.git_helpers import create_repository

runner = CliRunner()


def test_identity_help_lists_commands() -> None:
    result = runner.invoke(app, ["identity", "--help"])
    assert result.exit_code == 0
    for cmd in ("init", "status", "doctor", "clean", "reasons", "config"):
        assert cmd in result.stdout


def test_identity_init_status_doctor(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    assert runner.invoke(app, ["identity", "init"]).exit_code == 0
    assert (root / ".codetrials" / "identity" / "latest").is_dir()
    assert runner.invoke(app, ["identity", "status"]).exit_code == 0
    assert "state:" in runner.invoke(app, ["identity", "doctor"]).stdout


def test_identity_clean_confirm_gated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    runner.invoke(app, ["identity", "init"])
    assert "Dry run" in runner.invoke(app, ["identity", "clean"]).stdout
    assert (root / ".codetrials" / "identity").is_dir()
    runner.invoke(app, ["identity", "clean", "--confirm", "--no-dry-run"])
    assert not (root / ".codetrials" / "identity").is_dir()


def test_config_generate_and_validate() -> None:
    text = default_config()
    ok, errors = validate_config(text)
    assert ok, errors
    settings = parse_config(text)
    assert settings["privacy_profile"] == "source_free"
    assert settings["allow_live_access_changes"] is False
    assert settings["store_real_names"] is False


def test_config_rejects_unsafe() -> None:
    ok, errors = validate_config(default_config().replace(
        "allow_live_access_changes: false", "allow_live_access_changes: true"))
    assert not ok
    assert any("auto-grant" in e for e in errors)

    ok2, errors2 = validate_config(default_config().replace(
        "store_real_names: false", "store_real_names: true"))
    assert not ok2
    assert any("store_real_names" in e for e in errors2)

    ok3, errors3 = validate_config(default_config().replace(
        "allow_live_revocation: false", "allow_live_revocation: true"))
    assert not ok3
    assert any("auto-revoke" in e for e in errors3)


def test_config_rejects_malformed() -> None:
    assert not validate_config("not: [valid")[0]
    assert not validate_config("just a string")[0]


def test_config_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    runner.invoke(app, ["identity", "init"])
    out = runner.invoke(app, ["identity", "config", "init", "--out", "c.yaml"])
    assert out.exit_code == 0
    assert runner.invoke(app, ["identity", "config", "validate", "c.yaml"]).exit_code == 0
    assert runner.invoke(app, ["identity", "config", "show"]).exit_code == 0
