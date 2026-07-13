# pyright: reportUnknownMemberType=false
"""Batch 4: v3.5 source-free MCP auth and OAuth posture assessment."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.mcp_trust.auth import (
    assess_auth,
    assess_oauth,
    validate_auth_file,
    validate_oauth_file,
)
from codetrials.mcp_trust.inventory import ingest_fixture
from codetrials.mcp_trust.privacy import assert_mcp_public_artifact, find_raw_mcp_keys
from tests.git_helpers import create_repository

runner = CliRunner()


def _inventory_file(tmp_path: Path, raw: dict[str, object], name: str = "inventory.json") -> Path:
    fixture = tmp_path / f"fixture-{name}"
    fixture.write_text(json.dumps(raw), encoding="utf-8")
    artifact = ingest_fixture(fixture)
    out = tmp_path / name
    out.write_text(json.dumps(artifact.to_public_dict()), encoding="utf-8")
    return out


def _raw_inventory(
    *,
    auth: object,
    transport: str = "http",
    permissions: list[str] | None = None,
    scopes: list[str] | None = None,
) -> dict[str, object]:
    return {
        "label": "fixture mcp auth posture",
        "server": {
            "name": "private-fixture.example.internal",
            "url": "https://private-fixture.example.internal/mcp",
            "category": "code-hosting",
            "transport": transport,
            "auth": auth,
            "permissions": permissions or ["repository-read"],
            "credential_scopes": scopes or ["read"],
        },
        "tools": [
            {
                "name": "read_repository",
                "category": "repository-read",
                "description": "Read repository metadata.",
                "parameters": {"state": "string"},
                "permissions": permissions or ["repository-read"],
                "credential_scopes": scopes or ["read"],
            }
        ],
    }


@pytest.mark.parametrize(
    ("auth", "transport", "expected_posture", "expected_risk"),
    [
        ({"type": "oauth"}, "http", "auth_required", "low"),
        ("none", "http", "auth_missing", "high"),
        ("unknown", "http", "auth_unknown", "unknown"),
        ("optional", "http", "auth_optional", "medium"),
        ("none", "stdio", "not_applicable", "low"),
    ],
)
def test_auth_posture_buckets_are_source_free(
    tmp_path: Path,
    auth: object,
    transport: str,
    expected_posture: str,
    expected_risk: str,
) -> None:
    inventory = _inventory_file(tmp_path, _raw_inventory(auth=auth, transport=transport))

    posture = assess_auth(inventory)
    payload = posture.to_public_dict()
    text = json.dumps(payload, sort_keys=True)

    assert payload["auth_posture_bucket"] == expected_posture
    assert payload["risk_bucket"] == expected_risk
    assert find_raw_mcp_keys(payload) == []
    assert "private-fixture" not in text
    assert "Read repository" not in text
    assert_mcp_public_artifact(payload, source="mcp-auth-posture.json")


def test_auth_misconfigured_signal_becomes_high_risk(tmp_path: Path) -> None:
    inventory = _inventory_file(
        tmp_path,
        _raw_inventory(auth="required", permissions=["auth-misconfigured-signal"]),
    )

    posture = assess_auth(inventory)

    assert posture.auth_posture_bucket == "auth_misconfigured_signal"
    assert posture.risk_bucket == "high"


@pytest.mark.parametrize(
    ("auth", "scopes", "expected_posture", "expected_risk"),
    [
        (
            "oauth",
            ["oauth", "resource-indicator-present", "redirect-scoped"],
            "oauth_present_low_risk",
            "low",
        ),
        (
            "oauth",
            ["oauth", "dynamic-client-registration"],
            "dynamic_client_registration_risk",
            "high",
        ),
        ("oauth", ["oauth", "resource-indicator-missing"], "resource_indicator_missing", "high"),
        ("oauth", ["oauth", "redirect-scope-risk"], "redirect_scope_risk", "high"),
        (
            "oauth",
            ["oauth", "delegated-authorization-risk"],
            "delegated_authorization_risk",
            "medium",
        ),
        ("required", ["read"], "oauth_not_present", "low"),
    ],
)
def test_oauth_posture_buckets_are_source_free(
    tmp_path: Path,
    auth: str,
    scopes: list[str],
    expected_posture: str,
    expected_risk: str,
) -> None:
    inventory = _inventory_file(tmp_path, _raw_inventory(auth=auth, scopes=scopes))

    posture = assess_oauth(inventory)
    payload = posture.to_public_dict()
    text = json.dumps(payload, sort_keys=True)

    assert payload["oauth_posture_bucket"] == expected_posture
    assert payload["risk_bucket"] == expected_risk
    assert find_raw_mcp_keys(payload) == []
    assert "private-fixture" not in text
    assert "oauth_token" not in text
    assert_mcp_public_artifact(payload, source="mcp-oauth-posture.json")


def test_auth_and_oauth_cli_roundtrip(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    inventory = _inventory_file(tmp_path, _raw_inventory(auth={"type": "oauth"}))
    auth_out = root / "mcp-auth-posture.json"
    oauth_out = root / "mcp-oauth-posture.json"

    runner.invoke(app, ["mcp-trust", "init"])
    auth = runner.invoke(
        app,
        ["mcp-trust", "auth", "assess", "--from", str(inventory), "--out", str(auth_out)],
    )
    oauth = runner.invoke(
        app,
        ["mcp-trust", "oauth", "assess", "--from", str(inventory), "--out", str(oauth_out)],
    )
    auth_validate = runner.invoke(app, ["mcp-trust", "auth", "validate", str(auth_out)])
    oauth_validate = runner.invoke(app, ["mcp-trust", "oauth", "validate", str(oauth_out)])
    auth_explain = runner.invoke(app, ["mcp-trust", "auth", "explain", str(auth_out)])
    oauth_explain = runner.invoke(app, ["mcp-trust", "oauth", "explain", str(oauth_out)])

    assert auth.exit_code == 0, auth.stdout
    assert oauth.exit_code == 0, oauth.stdout
    assert auth_validate.exit_code == 0, auth_validate.stdout
    assert oauth_validate.exit_code == 0, oauth_validate.stdout
    assert auth_explain.exit_code == 0, auth_explain.stdout
    assert oauth_explain.exit_code == 0, oauth_explain.stdout
    assert validate_auth_file(auth_out).auth_posture_bucket == "auth_required"
    assert validate_oauth_file(oauth_out).oauth_posture_bucket == "oauth_present_low_risk"
    latest = root / ".codetrials" / "mcp-trust" / "latest"
    assert (latest / "mcp-auth-posture.json").is_file()
    assert (latest / "mcp-oauth-posture.json").is_file()


def test_auth_and_oauth_validation_reject_malformed_private_and_tampered(
    tmp_path: Path,
) -> None:
    malformed = tmp_path / "malformed.json"
    malformed.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="must be a JSON object"):
        validate_auth_file(malformed)
    with pytest.raises(ValueError, match="must be a JSON object"):
        validate_oauth_file(malformed)

    inventory = _inventory_file(tmp_path, _raw_inventory(auth="none"))
    auth_payload = assess_auth(inventory).to_public_dict()
    oauth_payload = assess_oauth(inventory).to_public_dict()

    private_auth = dict(auth_payload)
    private_auth["url"] = "https://example.invalid/mcp"
    private_auth_file = tmp_path / "private-auth.json"
    private_auth_file.write_text(json.dumps(private_auth), encoding="utf-8")
    with pytest.raises(ValueError, match="raw MCP/private keys rejected"):
        validate_auth_file(private_auth_file)

    private_oauth = dict(oauth_payload)
    private_oauth["token"] = "ghp_1234567890PRIVATE"
    private_oauth_file = tmp_path / "private-oauth.json"
    private_oauth_file.write_text(json.dumps(private_oauth), encoding="utf-8")
    with pytest.raises(ValueError, match="raw MCP/private keys rejected"):
        validate_oauth_file(private_oauth_file)

    tampered = dict(auth_payload)
    tampered["risk_bucket"] = "low"
    tampered_file = tmp_path / "tampered-auth.json"
    tampered_file.write_text(json.dumps(tampered), encoding="utf-8")
    with pytest.raises(ValueError, match="artifact_hash"):
        validate_auth_file(tampered_file)


def test_cli_help_lists_auth_and_oauth_commands() -> None:
    result = runner.invoke(app, ["mcp-trust", "--help"])
    assert result.exit_code == 0
    assert "auth" in result.stdout
    assert "oauth" in result.stdout

    for group in ("auth", "oauth"):
        help_result = runner.invoke(app, ["mcp-trust", group, "--help"])
        assert help_result.exit_code == 0
        for command in ("assess", "validate", "explain"):
            assert command in help_result.stdout
