# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""Batch 3: v3.4 live GitHub App manifests and local config safety."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.live.github_app import (
    build_manifest,
    profile_names,
    render_permissions,
    validate_manifest,
)
from codetrials.live.github_config import (
    default_config,
    doctor,
    parse_config,
    render_config,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_all_live_github_app_profiles_are_valid_and_source_free() -> None:
    for profile in profile_names():
        manifest = build_manifest(profile)
        assert validate_manifest(manifest) == []
        assert manifest["private_key_present"] is False
        assert "private_key" not in json.dumps(manifest).lower().replace(
            "private_key_present", "")
        permissions = manifest["default_permissions"]
        assert isinstance(permissions, dict)
        if profile == "observe-only":
            assert "write" not in permissions.values()
        if "contents" in permissions:
            assert permissions["contents"] == "read"


def test_live_github_manifest_validation_rejects_private_key_and_overbroad_observe() -> None:
    observe = build_manifest("observe-only")
    observe["default_permissions"] = {"metadata": "read", "checks": "write"}
    assert any("observe-only" in error for error in validate_manifest(observe))

    manifest = build_manifest("comment-only")
    manifest["private_key"] = "-----BEGIN PRIVATE KEY-----"
    assert any("private key" in error for error in validate_manifest(manifest))


def test_live_permissions_explanation_is_source_free() -> None:
    text = render_permissions("strict-gate").lower()

    assert "strict-gate" in text
    assert "does not collect source code" in text
    assert "private key material" in text
    assert "--confirm" in text
    for fake_claim in ("fortune 500", "soc 2 certified", "guaranteed compliance"):
        assert fake_claim not in text


def test_live_github_config_defaults_and_doctor_are_secret_safe(tmp_path: Path) -> None:
    config = default_config()
    text = render_config(config)

    assert "CODETRIALS_GITHUB_WEBHOOK_SECRET" in text
    assert "PRIVATE KEY" not in text
    parsed = parse_config(text)
    key_file = tmp_path / "key.pem"
    key_file.write_text("not read by tests\n", encoding="utf-8")
    result = doctor(
        parsed,
        environ={
            "CODETRIALS_GITHUB_APP_ID": "123",
            "CODETRIALS_GITHUB_PRIVATE_KEY_PATH": str(key_file),
            "CODETRIALS_GITHUB_WEBHOOK_SECRET": "super-secret-value",
        },
    )

    assert result["state"] == "github_config_valid"
    payload = json.dumps(result)
    assert "super-secret-value" not in payload
    assert "not read by tests" not in payload


def test_live_github_config_rejects_secret_values_and_extra_private_keys() -> None:
    raw = yaml.safe_load(render_config(default_config()))
    assert isinstance(raw, dict)
    raw["webhook_secret_env"] = "GHP_ACTUALSECRETVALUE"
    with pytest.raises(ValueError, match="secret value"):
        parse_config(yaml.safe_dump(raw), source="github-config.yaml")

    raw = yaml.safe_load(render_config(default_config()))
    raw["private_key"] = "-----BEGIN PRIVATE KEY-----"
    with pytest.raises(ValueError, match="extra_forbidden"):
        parse_config(yaml.safe_dump(raw), source="github-config.yaml")


def test_live_github_cli_manifest_permissions_and_config(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    runner.invoke(app, ["live", "init"])

    manifest_path = root / "github-app-manifest.json"
    manifest = runner.invoke(
        app,
        [
            "live",
            "github",
            "app",
            "manifest",
            "--profile",
            "observe-only",
            "--out",
            str(manifest_path),
        ],
    )
    validate = runner.invoke(app, ["live", "github", "app", "validate", str(manifest_path)])
    permissions_path = root / "github-permissions.md"
    permissions = runner.invoke(
        app,
        [
            "live",
            "github",
            "permissions",
            "explain",
            "--profile",
            "comment-only",
            "--out",
            str(permissions_path),
        ],
    )
    config_path = root / "github-config.yaml"
    config = runner.invoke(
        app, ["live", "github", "config", "init", "--out", str(config_path)])
    config_validate = runner.invoke(app, ["live", "github", "config", "validate", str(config_path)])
    config_doctor = runner.invoke(
        app, ["live", "github", "config", "doctor", "--from", str(config_path)])

    assert manifest.exit_code == 0, manifest.stdout
    assert validate.exit_code == 0, validate.stdout
    assert permissions.exit_code == 0, permissions.stdout
    assert config.exit_code == 0, config.stdout
    assert config_validate.exit_code == 0, config_validate.stdout
    assert config_doctor.exit_code == 0, config_doctor.stdout
    assert manifest_path.is_file()
    assert permissions_path.is_file()
    assert config_path.is_file()
    latest = root / ".codetrials" / "live" / "latest"
    assert (latest / "github-app-manifest.json").is_file()
    assert (latest / "github-permissions.md").is_file()
    assert (latest / "github-config.yaml").is_file()
