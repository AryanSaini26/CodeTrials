# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 2: exposure CLI, storage, and config."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.exposure import store
from codetrials.exposure.config import default_config, parse_config, validate_config
from tests.git_helpers import create_repository

runner = CliRunner()


def test_exposure_help_lists_commands() -> None:
    result = runner.invoke(app, ["exposure", "--help"])
    assert result.exit_code == 0
    for cmd in ("init", "status", "doctor", "clean", "reasons", "config"):
        assert cmd in result.stdout


def test_exposure_init_status_doctor(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    assert runner.invoke(app, ["exposure", "init"]).exit_code == 0
    assert (root / ".codetrials" / "exposure" / "latest").is_dir()
    assert runner.invoke(app, ["exposure", "status"]).exit_code == 0
    assert "state:" in runner.invoke(app, ["exposure", "doctor"]).stdout


def test_exposure_clean_confirm_gated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    runner.invoke(app, ["exposure", "init"])
    assert "Dry run" in runner.invoke(app, ["exposure", "clean"]).stdout
    assert (root / ".codetrials" / "exposure").is_dir()
    runner.invoke(app, ["exposure", "clean", "--confirm", "--no-dry-run"])
    assert not (root / ".codetrials" / "exposure").is_dir()


def test_exposure_config_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    assert runner.invoke(app, ["exposure", "config", "init"]).exit_code == 0
    cfg = root / ".codetrials" / "exposure" / "latest" / "exposure-config.yaml"
    assert cfg.is_file()
    assert runner.invoke(app, ["exposure", "config", "validate", str(cfg)]).exit_code == 0
    assert runner.invoke(app, ["exposure", "config", "show"]).exit_code == 0


def test_store_roundtrip(tmp_path: Path) -> None:
    store.init_layout(tmp_path)
    assert store.is_initialized(tmp_path)
    store.save_latest(tmp_path, "exposure-graph.json", {"nodes": [], "edges": []})
    assert store.load_latest(tmp_path, "exposure-graph.json") == {"nodes": [], "edges": []}
    store.save_latest(tmp_path, "exposure-graph.dot", "digraph {}\n")
    assert store.load_latest(tmp_path, "exposure-graph.dot") == "digraph {}\n"
    store.save_record(tmp_path, "graphs", "g1", {"a": 1})
    assert store.load_record(tmp_path, "graphs", "latest") == {"a": 1}


def test_store_status_and_doctor(tmp_path: Path) -> None:
    store.init_layout(tmp_path)
    summary = store.status_summary(tmp_path)
    assert summary["initialized"] is True
    assert summary["exposure-graph.json"] is False
    doctor = store.doctor(tmp_path)
    assert doctor["state"] == "exposure_insufficient_evidence"
    store.save_latest(tmp_path, "exposure-graph.json", {"nodes": []})
    assert store.doctor(tmp_path)["state"] == "exposure_low"


def test_store_clean_confirm_gated(tmp_path: Path) -> None:
    store.init_layout(tmp_path)
    assert store.clean(tmp_path, confirm=False)
    assert store.is_initialized(tmp_path)
    store.clean(tmp_path, confirm=True)
    assert not store.is_initialized(tmp_path)


def test_default_config_valid_and_source_free() -> None:
    text = default_config()
    ok, errors = validate_config(text)
    assert ok, errors
    settings = parse_config(text)
    assert settings["privacy_profile"] == "source_free"
    assert settings["allow_live_discovery"] is False
    assert settings["allow_live_remediation"] is False
    assert settings["remediation_confirm_required"] is True


def test_config_rejects_unsafe() -> None:
    unsafe = default_config().replace(
        "allow_live_discovery: false", "allow_live_discovery: true")
    ok, errors = validate_config(unsafe)
    assert ok is False
    assert any("allow_live_discovery" in e for e in errors)

    unsafe2 = default_config().replace(
        "allow_live_remediation: false", "allow_live_remediation: true")
    ok2, errors2 = validate_config(unsafe2)
    assert ok2 is False
    assert any("allow_live_remediation" in e for e in errors2)

    unsafe3 = default_config().replace("confirm_required: true", "confirm_required: false")
    ok3, _errors3 = validate_config(unsafe3)
    assert ok3 is False


def test_config_rejects_bad_version() -> None:
    ok, errors = validate_config('version: "9.9"\nprivacy_profile: source_free\n')
    assert ok is False
    assert any("version" in e for e in errors)


def test_parse_config_defaults_on_empty() -> None:
    settings = parse_config(None)
    assert settings["mode"] == "fixture_first"
    assert settings["safe_fixture_only"] is True
