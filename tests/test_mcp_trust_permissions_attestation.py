# pyright: reportUnknownMemberType=false
"""Batch 6: v3.5 permission/data-flow risk and capability attestation."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.mcp_trust.attestation import (
    generate_fixture_attestation,
    validate_attestation_file,
    verify_attestation,
    verify_attestation_file,
)
from codetrials.mcp_trust.inventory import ingest_fixture
from codetrials.mcp_trust.permissions import analyze_permissions, validate_permission_file
from codetrials.mcp_trust.privacy import assert_mcp_public_artifact, find_raw_mcp_keys
from tests.git_helpers import create_repository

runner = CliRunner()


def _raw_inventory(
    *,
    transport: str = "stdio",
    permissions: list[str] | None = None,
    scopes: list[str] | None = None,
    tool_category: str = "repository-read",
    include_tool: bool = True,
) -> dict[str, object]:
    tools: list[dict[str, object]] = []
    if include_tool:
        tools.append({
            "name": "fixture_tool",
            "category": tool_category,
            "description": "Fixture tool metadata.",
            "parameters": {"state": "string"},
            "permissions": permissions if permissions is not None else ["repository-read"],
            "credential_scopes": scopes if scopes is not None else ["read"],
        })
    return {
        "label": "fixture mcp permissions",
        "server": {
            "name": "private-permissions.example.internal",
            "url": "https://private-permissions.example.internal/mcp",
            "category": "code-hosting",
            "transport": transport,
            "auth": "required",
            "permissions": permissions if permissions is not None else ["repository-read"],
            "credential_scopes": scopes if scopes is not None else ["read"],
        },
        "tools": tools,
    }


def _inventory_file(tmp_path: Path, raw: dict[str, object], name: str = "inventory.json") -> Path:
    fixture = tmp_path / f"fixture-{name}"
    fixture.write_text(json.dumps(raw), encoding="utf-8")
    artifact = ingest_fixture(fixture)
    out = tmp_path / name
    out.write_text(json.dumps(artifact.to_public_dict()), encoding="utf-8")
    return out


@pytest.mark.parametrize(
    ("raw", "expected_category", "expected_risk"),
    [
        (_raw_inventory(), None, "low"),
        (_raw_inventory(transport="http"), "network_access", "medium"),
        (_raw_inventory(permissions=["repo-write"]), "github_write_access", "medium"),
        (_raw_inventory(permissions=["shell-access"]), "shell_access", "high"),
        (_raw_inventory(permissions=["credential-access"]), "credential_access", "high"),
        (
            _raw_inventory(transport="http", permissions=["credential-access"]),
            "secret_to_network_flow",
            "critical",
        ),
        (_raw_inventory(include_tool=False, permissions=[]), "unknown_permission_risk", "unknown"),
    ],
)
def test_permission_risk_buckets_are_source_free(
    tmp_path: Path,
    raw: dict[str, object],
    expected_category: str | None,
    expected_risk: str,
) -> None:
    inventory = _inventory_file(tmp_path, raw)

    artifact = analyze_permissions(inventory)
    payload = artifact.to_public_dict()
    text = json.dumps(payload, sort_keys=True)

    assert payload["permission_risk_bucket"] == expected_risk
    if expected_category is not None:
        assert expected_category in artifact.risk_categories
    assert find_raw_mcp_keys(payload) == []
    assert "private-permissions" not in text
    assert "Fixture tool metadata" not in text
    assert_mcp_public_artifact(payload, source="tool-permission-risk.json")


def test_permission_cli_roundtrip(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    inventory = _inventory_file(
        tmp_path,
        _raw_inventory(transport="http", permissions=["credential-access"]),
    )
    out = root / "tool-permission-risk.json"

    runner.invoke(app, ["mcp-trust", "init"])
    analyze = runner.invoke(
        app,
        ["mcp-trust", "permissions", "analyze", "--from", str(inventory), "--out", str(out)],
    )
    validate = runner.invoke(app, ["mcp-trust", "permissions", "validate", str(out)])
    explain = runner.invoke(app, ["mcp-trust", "permissions", "explain", str(out)])

    assert analyze.exit_code == 0, analyze.stdout
    assert validate.exit_code == 0, validate.stdout
    assert explain.exit_code == 0, explain.stdout
    assert validate_permission_file(out).permission_risk_bucket == "critical"
    assert (root / ".codetrials" / "mcp-trust" / "latest" / "tool-permission-risk.json").is_file()


def test_permission_validation_rejects_private_and_tampered_artifacts(tmp_path: Path) -> None:
    inventory = _inventory_file(tmp_path, _raw_inventory())
    payload = analyze_permissions(inventory).to_public_dict()

    private_payload = dict(payload)
    private_payload["tool_output"] = "raw private output"
    private_file = tmp_path / "private-permission.json"
    private_file.write_text(json.dumps(private_payload), encoding="utf-8")
    with pytest.raises(ValueError, match="raw MCP/private keys rejected"):
        validate_permission_file(private_file)

    tampered = dict(payload)
    tampered["permission_risk_bucket"] = "critical"
    tampered_file = tmp_path / "tampered-permission.json"
    tampered_file.write_text(json.dumps(tampered), encoding="utf-8")
    with pytest.raises(ValueError, match="artifact_hash"):
        validate_permission_file(tampered_file)


def test_attestation_fixture_validates_verifies_and_stays_source_free() -> None:
    artifact = generate_fixture_attestation()
    payload = artifact.to_public_dict()
    text = json.dumps(payload, sort_keys=True)

    assert artifact.attestation_status_bucket == "attested"
    assert artifact.signature_status_bucket == "valid"
    assert artifact.freshness_bucket == "fresh"
    assert verify_attestation(artifact)
    assert find_raw_mcp_keys(payload) == []
    assert "private" not in text
    assert_mcp_public_artifact(payload, source="capability-attestation.json")


def test_attestation_missing_stale_and_tampered_behaviors(tmp_path: Path) -> None:
    missing = generate_fixture_attestation(status="missing", freshness="unknown")
    stale = generate_fixture_attestation(status="stale", freshness="stale")

    assert not verify_attestation(missing)
    assert not verify_attestation(stale)
    assert "MCP_CAPABILITY_ATTESTATION_MISSING" in missing.reason_codes
    assert "MCP_CAPABILITY_ATTESTATION_MISSING" in stale.reason_codes

    good = generate_fixture_attestation().to_public_dict()
    good_file = tmp_path / "attestation.json"
    good_file.write_text(json.dumps(good), encoding="utf-8")
    assert verify_attestation_file(good_file)

    tampered = dict(good)
    tampered["freshness_bucket"] = "stale"
    tampered_file = tmp_path / "tampered-attestation.json"
    tampered_file.write_text(json.dumps(tampered), encoding="utf-8")
    with pytest.raises(ValueError, match="artifact_hash"):
        validate_attestation_file(tampered_file)

    private_payload = dict(good)
    private_payload["token"] = "ghp_PRIVATE"
    private_file = tmp_path / "private-attestation.json"
    private_file.write_text(json.dumps(private_payload), encoding="utf-8")
    with pytest.raises(ValueError, match="raw MCP/private keys rejected"):
        validate_attestation_file(private_file)


def test_attestation_cli_roundtrip(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    out = root / "capability-attestation.json"

    runner.invoke(app, ["mcp-trust", "init"])
    generated = runner.invoke(
        app,
        ["mcp-trust", "attest", "generate-fixture", "--out", str(out)],
    )
    validate = runner.invoke(app, ["mcp-trust", "attest", "validate", str(out)])
    verify = runner.invoke(app, ["mcp-trust", "attest", "verify", str(out)])
    explain = runner.invoke(app, ["mcp-trust", "attest", "explain", str(out)])

    assert generated.exit_code == 0, generated.stdout
    assert validate.exit_code == 0, validate.stdout
    assert verify.exit_code == 0, verify.stdout
    assert explain.exit_code == 0, explain.stdout
    assert validate_attestation_file(out).attestation_status_bucket == "attested"
    assert (root / ".codetrials" / "mcp-trust" / "latest" / "capability-attestation.json").is_file()


def test_mcp_trust_help_lists_permission_and_attestation_commands() -> None:
    result = runner.invoke(app, ["mcp-trust", "--help"])
    assert result.exit_code == 0
    assert "permissions" in result.stdout
    assert "attest" in result.stdout

    permission_help = runner.invoke(app, ["mcp-trust", "permissions", "--help"])
    attest_help = runner.invoke(app, ["mcp-trust", "attest", "--help"])
    assert permission_help.exit_code == 0
    assert attest_help.exit_code == 0
    for command in ("analyze", "validate", "explain"):
        assert command in permission_help.stdout
    for command in ("generate-fixture", "validate", "verify", "explain"):
        assert command in attest_help.stdout
