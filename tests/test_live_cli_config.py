# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""Batch 2: v3.4 live CLI, storage, and source-free config."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.live import store
from codetrials.live.config import default_config, parse_config, render_config
from tests.git_helpers import create_repository

runner = CliRunner()


def test_live_help_lists_core_commands() -> None:
    result = runner.invoke(app, ["live", "--help"])

    assert result.exit_code == 0
    for command in ("init", "status", "doctor", "clean", "config"):
        assert command in result.stdout


def test_live_init_status_doctor_and_clean(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    init = runner.invoke(app, ["live", "init", "--out", str(root / ".codetrials/live/latest")])

    assert init.exit_code == 0, init.stdout
    assert (root / ".codetrials" / "live" / "latest").is_dir()
    assert (root / ".codetrials" / "live" / "latest" / "reports").is_dir()
    for kind in store.RECORD_KINDS:
        assert (root / ".codetrials" / "live" / kind).is_dir(), kind
    status = runner.invoke(app, ["live", "status"])
    assert status.exit_code == 0, status.stdout
    assert "live-config.yaml" in status.stdout
    doctor = runner.invoke(app, ["live", "doctor"])
    assert doctor.exit_code == 0, doctor.stdout
    assert "state:" in doctor.stdout

    dry = runner.invoke(app, ["live", "clean", "--dry-run"])
    assert dry.exit_code == 0, dry.stdout
    assert "Dry run" in dry.stdout
    assert (root / ".codetrials" / "live").is_dir()
    cleaned = runner.invoke(app, ["live", "clean", "--confirm", "--no-dry-run"])
    assert cleaned.exit_code == 0, cleaned.stdout
    assert not (root / ".codetrials" / "live").is_dir()


def test_live_store_roundtrip(tmp_path: Path) -> None:
    base = store.init_layout(tmp_path)

    assert base == tmp_path / ".codetrials" / "live"
    assert store.is_initialized(tmp_path)
    store.save_latest(tmp_path, "live-health.json", {"state": "live_ready"})
    assert store.load_latest(tmp_path, "live-health.json") == {"state": "live_ready"}
    summary = store.status_summary(tmp_path)
    assert summary["initialized"] is True
    assert summary["live-health.json"] is True
    assert store.doctor(tmp_path)["state"] == "live_ready"


def test_live_config_defaults_are_safe_and_source_free() -> None:
    config = default_config()
    payload = config.model_dump(mode="json")

    assert payload["default_publish_mode"] == "dry_run"
    assert payload["allow_live_publish"] is False
    assert payload["privacy_profile"] == "source_free"
    parsed = parse_config(render_config(config))
    assert parsed == config


def test_live_config_rejects_invalid_and_unsafe_fields() -> None:
    raw = yaml.safe_load(render_config(default_config()))
    assert isinstance(raw, dict)
    raw["allow_live_publish"] = True
    with pytest.raises(ValueError, match="allow_live_publish"):
        parse_config(yaml.safe_dump(raw), source="unsafe.yaml")

    raw = yaml.safe_load(render_config(default_config()))
    raw["path"] = "/private/repo"
    with pytest.raises(ValueError, match="extra_forbidden"):
        parse_config(yaml.safe_dump(raw), source="extra.yaml")


def test_live_config_cli_init_validate_show(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    runner.invoke(app, ["live", "init"])
    out = root / "live-config.yaml"

    init = runner.invoke(app, ["live", "config", "init", "--out", str(out)])
    validate = runner.invoke(app, ["live", "config", "validate", str(out)])
    show = runner.invoke(app, ["live", "config", "show", "--from", str(out)])

    assert init.exit_code == 0, init.stdout
    assert out.is_file()
    assert (root / ".codetrials" / "live" / "latest" / "live-config.yaml").is_file()
    assert validate.exit_code == 0, validate.stdout
    assert "Live config valid" in validate.stdout
    assert show.exit_code == 0, show.stdout
    assert "allow_live_publish: false" in show.stdout
    assert "default_publish_mode: dry_run" in show.stdout
