# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""Batch 2: v3.5 MCP Trust CLI, storage, and config."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.mcp_trust import store
from codetrials.mcp_trust.config import default_config, parse_config, render_config
from codetrials.mcp_trust.privacy import assert_mcp_public_artifact, find_raw_mcp_keys
from tests.git_helpers import create_repository

runner = CliRunner()


def test_mcp_trust_help_lists_core_commands() -> None:
    result = runner.invoke(app, ["mcp-trust", "--help"])

    assert result.exit_code == 0
    for command in (
        "init",
        "status",
        "doctor",
        "clean",
        "config",
        "inventory",
        "auth",
        "oauth",
        "descriptors",
        "drift",
        "permissions",
        "attest",
        "policy",
        "mcp-bom",
        "evidence",
        "proof",
        "pr-comment",
        "check",
        "feed",
        "benchmark",
        "demo",
        "privacy",
    ):
        assert command in result.stdout


def test_mcp_trust_init_status_doctor_and_clean(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    init = runner.invoke(
        app,
        ["mcp-trust", "init", "--out", str(root / ".codetrials/mcp-trust/latest")],
    )

    assert init.exit_code == 0, init.stdout
    assert (root / ".codetrials" / "mcp-trust" / "latest").is_dir()
    assert (root / ".codetrials" / "mcp-trust" / "latest" / "reports").is_dir()
    for kind in store.RECORD_KINDS:
        assert (root / ".codetrials" / "mcp-trust" / kind).is_dir(), kind
    status = runner.invoke(app, ["mcp-trust", "status"])
    assert status.exit_code == 0, status.stdout
    assert "mcp-trust-config.yaml" in status.stdout
    doctor = runner.invoke(app, ["mcp-trust", "doctor"])
    assert doctor.exit_code == 0, doctor.stdout
    assert "state:" in doctor.stdout

    dry = runner.invoke(app, ["mcp-trust", "clean", "--dry-run"])
    assert dry.exit_code == 0, dry.stdout
    assert "Dry run" in dry.stdout
    assert (root / ".codetrials" / "mcp-trust").is_dir()
    cleaned = runner.invoke(app, ["mcp-trust", "clean", "--confirm"])
    assert cleaned.exit_code == 0, cleaned.stdout
    assert not (root / ".codetrials" / "mcp-trust").is_dir()


def test_mcp_trust_store_roundtrip_and_privacy(tmp_path: Path) -> None:
    base = store.init_layout(tmp_path)

    assert base == tmp_path / ".codetrials" / "mcp-trust"
    assert store.is_initialized(tmp_path)
    store.save_latest(
        tmp_path,
        "mcp-auth-posture.json",
        {"schema_version": "3.5", "auth_posture_bucket": "auth_required"},
    )
    assert store.load_latest(tmp_path, "mcp-auth-posture.json") == {
        "schema_version": "3.5",
        "auth_posture_bucket": "auth_required",
    }
    summary = store.status_summary(tmp_path)
    assert summary["initialized"] is True
    assert summary["mcp-auth-posture.json"] is True
    assert store.doctor(tmp_path)["state"] == "mcp_trust_ready"

    payload = {"tool": {"raw_tool_description": "private fixture text"}}
    assert find_raw_mcp_keys(payload) == ["tool.raw_tool_description"]
    with pytest.raises(ValueError, match="raw MCP/private keys rejected"):
        store.save_latest(tmp_path, "normalized-mcp-inventory.json", payload)


def test_mcp_trust_config_defaults_are_safe_and_source_free() -> None:
    config = default_config()
    payload = config.model_dump(mode="json")

    assert payload["default_live_mode"] == "dry_run"
    assert payload["allow_live_discovery"] is False
    assert payload["allow_live_assessments"] is False
    assert payload["privacy_profile"] == "source_free"
    assert payload["descriptors"]["store_raw_descriptions"] is False
    assert payload["drift"]["compare_hashes_only"] is True
    parsed = parse_config(render_config(config))
    assert parsed == config
    assert_mcp_public_artifact(render_config(config), source="mcp-trust-config.yaml")


def test_mcp_trust_config_rejects_invalid_and_unsafe_fields() -> None:
    raw = yaml.safe_load(render_config(default_config()))
    assert isinstance(raw, dict)
    raw["allow_live_discovery"] = True
    with pytest.raises(ValueError, match="allow_live_discovery"):
        parse_config(yaml.safe_dump(raw), source="unsafe.yaml")

    raw = yaml.safe_load(render_config(default_config()))
    raw["allow_live_assessments"] = True
    with pytest.raises(ValueError, match="allow_live_assessments"):
        parse_config(yaml.safe_dump(raw), source="unsafe-live.yaml")

    raw = yaml.safe_load(render_config(default_config()))
    raw["descriptors"]["store_raw_descriptions"] = True
    with pytest.raises(ValueError, match="store_raw_descriptions"):
        parse_config(yaml.safe_dump(raw), source="raw-desc.yaml")

    raw = yaml.safe_load(render_config(default_config()))
    raw["server_url"] = "https://example.invalid/private"
    with pytest.raises(ValueError, match="extra_forbidden"):
        parse_config(yaml.safe_dump(raw), source="extra.yaml")


def test_mcp_trust_config_cli_init_validate_show(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    runner.invoke(app, ["mcp-trust", "init"])
    out = root / "mcp-trust-config.yaml"

    init = runner.invoke(app, ["mcp-trust", "config", "init", "--out", str(out)])
    validate = runner.invoke(app, ["mcp-trust", "config", "validate", str(out)])
    show = runner.invoke(app, ["mcp-trust", "config", "show", "--from", str(out)])

    assert init.exit_code == 0, init.stdout
    assert out.is_file()
    assert (root / ".codetrials" / "mcp-trust" / "latest" / "mcp-trust-config.yaml").is_file()
    assert validate.exit_code == 0, validate.stdout
    assert "MCP Trust config valid" in validate.stdout
    assert show.exit_code == 0, show.stdout
    assert "allow_live_discovery: false" in show.stdout
    assert "allow_live_assessments: false" in show.stdout
    assert "store_raw_descriptions: false" in show.stdout
