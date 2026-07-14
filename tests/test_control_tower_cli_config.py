# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 2: Control Tower CLI, storage, and config."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.control_tower import store
from codetrials.control_tower.config import default_config, parse_config, validate_config
from tests.git_helpers import create_repository

runner = CliRunner()


def test_control_tower_help_lists_commands() -> None:
    result = runner.invoke(app, ["control-tower", "--help"])
    assert result.exit_code == 0
    for cmd in ("init", "status", "doctor", "clean", "reasons", "config"):
        assert cmd in result.stdout


def test_init_status_doctor(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    assert runner.invoke(app, ["control-tower", "init"]).exit_code == 0
    assert (root / ".codetrials" / "control-tower" / "latest").is_dir()
    assert runner.invoke(app, ["control-tower", "status"]).exit_code == 0
    assert "state:" in runner.invoke(app, ["control-tower", "doctor"]).stdout


def test_clean_confirm_gated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    runner.invoke(app, ["control-tower", "init"])
    assert "Dry run" in runner.invoke(app, ["control-tower", "clean"]).stdout
    assert (root / ".codetrials" / "control-tower").is_dir()
    runner.invoke(app, ["control-tower", "clean", "--confirm", "--no-dry-run"])
    assert not (root / ".codetrials" / "control-tower").is_dir()


def test_config_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    assert runner.invoke(app, ["control-tower", "config", "init"]).exit_code == 0
    cfg = root / ".codetrials" / "control-tower" / "latest" / "control-tower-config.yaml"
    assert cfg.is_file()
    assert runner.invoke(app, ["control-tower", "config", "validate", str(cfg)]).exit_code == 0
    assert runner.invoke(app, ["control-tower", "config", "show"]).exit_code == 0


def test_store_roundtrip(tmp_path: Path) -> None:
    store.init_layout(tmp_path)
    assert store.is_initialized(tmp_path)
    store.save_latest(tmp_path, "posture-snapshot.json", {"snapshot_hash": "h"})
    assert store.load_latest(tmp_path, "posture-snapshot.json") == {"snapshot_hash": "h"}
    store.save_latest(tmp_path, "weekly-agentic-risk-digest.md", "# digest\n")
    assert store.load_latest(tmp_path, "weekly-agentic-risk-digest.md") == "# digest\n"
    store.save_record(tmp_path, "snapshots", "s1", {"a": 1})
    assert store.load_record(tmp_path, "snapshots", "latest") == {"a": 1}


def test_store_status_and_doctor(tmp_path: Path) -> None:
    store.init_layout(tmp_path)
    summary = store.status_summary(tmp_path)
    assert summary["initialized"] is True
    assert summary["posture-snapshot.json"] is False
    assert store.doctor(tmp_path)["state"] == "control_tower_insufficient_evidence"
    store.save_latest(tmp_path, "posture-snapshot.json", {"snapshot_hash": "h"})
    assert store.doctor(tmp_path)["state"] == "control_tower_healthy"


def test_default_config_valid_and_source_free() -> None:
    text = default_config()
    ok, errors = validate_config(text)
    assert ok, errors
    settings = parse_config(text)
    assert settings["privacy_profile"] == "source_free"
    assert settings["allow_background_daemon"] is False
    assert settings["allow_live_exports"] is False
    assert settings["allow_live_remediation"] is False
    assert settings["exports_confirm_required"] is True


def test_config_rejects_unsafe() -> None:
    for field in ("allow_background_daemon", "allow_live_exports", "allow_live_remediation"):
        unsafe = default_config().replace(f"{field}: false", f"{field}: true")
        ok, errors = validate_config(unsafe)
        assert ok is False, field
        assert any(field in e for e in errors)

    ok2, _errors2 = validate_config(
        default_config().replace("confirm_required: true", "confirm_required: false"))
    assert ok2 is False


def test_config_rejects_bad_version() -> None:
    ok, errors = validate_config('version: "9.9"\nprivacy_profile: source_free\n')
    assert ok is False
    assert any("version" in e for e in errors)
