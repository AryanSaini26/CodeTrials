from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.pilot.github_app import (
    build_manifest,
    explain_permissions,
    is_valid_manifest,
    profile_names,
    validate_manifest,
)
from codetrials.pilot.runtime_store import init_runtime_layout
from codetrials.risk import scan_and_redact


def test_every_pilot_github_app_profile_generates_valid_manifest() -> None:
    for profile in profile_names():
        manifest = build_manifest(profile)
        assert is_valid_manifest(manifest), profile
        assert manifest["profile"] == profile
        assert manifest["public"] is False
        assert manifest["private_key_present"] is False
        assert "PRIVATE KEY" not in json.dumps(manifest)
        assert not scan_and_redact(json.dumps(manifest), f"{profile}.json").matches


def test_observe_only_profile_is_least_privilege() -> None:
    manifest = build_manifest("observe-only")
    permissions = cast("dict[str, str]", manifest["default_permissions"])
    assert isinstance(permissions, dict)
    assert permissions
    assert all(level == "read" for level in permissions.values())
    assert "contents" not in permissions


def test_pr_protection_profile_limits_write_permissions() -> None:
    explanation = explain_permissions(build_manifest("pr-protection"))
    write_permissions = cast("list[str]", explanation["write_permissions"])
    read_only_permissions = cast("list[str]", explanation["read_only_permissions"])

    assert explanation["least_privilege"] is True
    assert write_permissions == ["checks", "pull_requests"]
    assert "contents" in read_only_permissions


def test_pilot_manifest_validation_rejects_private_keys_and_writes() -> None:
    manifest = build_manifest("observe-only")
    manifest["default_permissions"] = {"metadata": "read", "checks": "write"}
    assert any("observe-only" in error for error in validate_manifest(manifest))

    secret_manifest = build_manifest("trust-evidence")
    secret_manifest["pem"] = "-----BEGIN RSA PRIVATE KEY-----\nabc\n-----END RSA PRIVATE KEY-----"
    assert any("private key" in error.lower() for error in validate_manifest(secret_manifest))


def test_runtime_init_writes_observe_only_manifest(tmp_path: Path) -> None:
    latest = init_runtime_layout(tmp_path)
    manifest = cast(
        "dict[str, object]",
        json.loads((latest / "github-app-manifest.json").read_text(encoding="utf-8")),
    )

    assert manifest["profile"] == "observe-only"
    assert is_valid_manifest(manifest)


def test_pilot_github_app_cli_round_trip(tmp_path: Path) -> None:
    runner = CliRunner()

    for profile in profile_names():
        out = tmp_path / f"{profile}.json"
        manifest_result = runner.invoke(
            app,
            [
                "pilot",
                "github-app",
                "manifest",
                "--profile",
                profile,
                "--out",
                str(out),
            ],
        )
        assert manifest_result.exit_code == 0, manifest_result.output

        validate_result = runner.invoke(app, ["pilot", "github-app", "validate", str(out)])
        assert validate_result.exit_code == 0, validate_result.output

        explain_result = runner.invoke(
            app,
            ["pilot", "github-app", "permissions", "explain", str(out)],
        )
        assert explain_result.exit_code == 0, explain_result.output
        assert profile in explain_result.output
