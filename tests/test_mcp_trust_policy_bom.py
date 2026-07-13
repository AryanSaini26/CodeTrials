# pyright: reportUnknownMemberType=false
"""Batch 7: v3.5 MCP trust policy engine and MCP-BOM."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.mcp_trust.attestation import generate_fixture_attestation
from codetrials.mcp_trust.auth import assess_auth_inventory, assess_oauth_inventory
from codetrials.mcp_trust.bom import build_bom, validate_bom_file
from codetrials.mcp_trust.inventory import McpInventoryArtifact, ingest_fixture
from codetrials.mcp_trust.permissions import analyze_permission_inventory
from codetrials.mcp_trust.policy import (
    evaluate_policy,
    load_policy_file,
    render_policy,
    validate_decision_file,
)
from codetrials.mcp_trust.privacy import assert_mcp_public_artifact, find_raw_mcp_keys
from codetrials.mcp_trust.risk import compare_inventory_drift, scan_descriptor_inventory
from codetrials.mcp_trust.store import init_layout, latest_dir, save_latest
from tests.git_helpers import create_repository

runner = CliRunner()


def _raw_inventory(
    *,
    label: str = "fixture mcp policy",
    transport: str = "stdio",
    auth: str = "required",
    permissions: list[str] | None = None,
    tool_category: str = "repository-read",
    attestation: str = "attested",
) -> dict[str, object]:
    return {
        "label": label,
        "server": {
            "name": "private-policy.example.internal",
            "url": "https://private-policy.example.internal/mcp",
            "category": "code-hosting",
            "transport": transport,
            "auth": auth,
            "permissions": permissions if permissions is not None else ["repository-read"],
            "capability_attestation": attestation,
        },
        "tools": [
            {
                "name": "fixture_tool",
                "category": tool_category,
                "description": "Fixture tool metadata that must not persist.",
                "parameters": {"state": "string"},
                "permissions": permissions if permissions is not None else ["repository-read"],
            }
        ],
    }


def _inventory(tmp_path: Path, raw: dict[str, object], name: str) -> McpInventoryArtifact:
    fixture = tmp_path / f"{name}.json"
    fixture.write_text(json.dumps(raw), encoding="utf-8")
    return ingest_fixture(fixture)


def _write_evidence(repo_root: Path, inventory: McpInventoryArtifact) -> None:
    init_layout(repo_root)
    save_latest(repo_root, "normalized-mcp-inventory.json", inventory.to_public_dict())
    save_latest(
        repo_root,
        "mcp-auth-posture.json",
        assess_auth_inventory(inventory).to_public_dict(),
    )
    save_latest(
        repo_root,
        "mcp-oauth-posture.json",
        assess_oauth_inventory(inventory).to_public_dict(),
    )
    save_latest(
        repo_root,
        "tool-descriptor-risk.json",
        scan_descriptor_inventory(inventory).to_public_dict(),
    )
    save_latest(
        repo_root,
        "tool-permission-risk.json",
        analyze_permission_inventory(inventory).to_public_dict(),
    )
    save_latest(
        repo_root,
        "tool-drift-risk.json",
        compare_inventory_drift(inventory, inventory).to_public_dict(),
    )
    save_latest(
        repo_root,
        "capability-attestation.json",
        generate_fixture_attestation().to_public_dict(),
    )


def test_policy_template_is_valid_source_free_yaml(tmp_path: Path) -> None:
    policy_file = tmp_path / "mcp-trust-policy.yaml"
    policy_file.write_text(render_policy(), encoding="utf-8")

    policy = load_policy_file(policy_file)
    payload = policy.to_public_dict()

    assert policy.name == "default_mcp_trust_policy"
    assert "descriptor_poisoning" in policy.block_on
    assert find_raw_mcp_keys(payload) == []
    assert_mcp_public_artifact(payload, source="mcp-trust-policy.yaml")


def test_policy_trusted_warn_approval_block_and_insufficient_paths(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    trusted_inventory = _inventory(tmp_path, _raw_inventory(), "trusted")
    _write_evidence(root, trusted_inventory)

    trusted = evaluate_policy(root)
    assert trusted.policy_decision == "mcp_trusted"
    assert trusted.risk_bucket == "low"

    warning_inventory = _inventory(
        tmp_path,
        _raw_inventory(permissions=["filesystem-access"]),
        "warning",
    )
    _write_evidence(root, warning_inventory)
    warning = evaluate_policy(root)
    assert warning.policy_decision == "mcp_warn"
    assert warning.risk_bucket == "medium"

    dcr_inventory = _inventory(
        tmp_path,
        _raw_inventory(transport="http", permissions=["dynamic_client_registration"]),
        "dcr",
    )
    _write_evidence(root, dcr_inventory)
    approval = evaluate_policy(root)
    assert approval.policy_decision == "mcp_requires_approval"
    assert "MCP_POLICY_APPROVAL_OAUTH_DCR_NETWORK" in approval.reason_codes

    missing_auth_inventory = _inventory(
        tmp_path,
        _raw_inventory(transport="http", auth="none"),
        "missing-auth",
    )
    _write_evidence(root, missing_auth_inventory)
    blocked_auth = evaluate_policy(root)
    assert blocked_auth.policy_decision == "mcp_block"
    assert "MCP_POLICY_BLOCK_AUTH_MISSING" in blocked_auth.reason_codes

    poisoning_inventory = _inventory(
        tmp_path,
        _raw_inventory(tool_category="tool_poisoning_signal"),
        "poisoning",
    )
    _write_evidence(root, poisoning_inventory)
    blocked_descriptor = evaluate_policy(root)
    assert blocked_descriptor.policy_decision == "mcp_block"
    assert "MCP_POLICY_BLOCK_DESCRIPTOR_POISONING" in blocked_descriptor.reason_codes

    sparse_root = create_repository(tmp_path / "sparse")
    init_layout(sparse_root)
    insufficient = evaluate_policy(sparse_root)
    assert insufficient.policy_decision == "mcp_insufficient_evidence"
    assert "inventory" in insufficient.missing_evidence


def test_policy_approval_for_drift_and_invalid_policy(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    baseline = _inventory(tmp_path, _raw_inventory(label="baseline"), "baseline")
    current = _inventory(
        tmp_path,
        _raw_inventory(
            label="current",
            permissions=["repository-read", "filesystem-access"],
            tool_category="repository-write",
        ),
        "current",
    )
    _write_evidence(root, current)
    save_latest(
        root,
        "tool-drift-risk.json",
        compare_inventory_drift(baseline, current).to_public_dict(),
    )

    decision = evaluate_policy(root)

    assert decision.policy_decision == "mcp_requires_approval"
    assert "MCP_POLICY_APPROVAL_DRIFT_PERMISSION_EXPANSION" in decision.reason_codes

    invalid_policy = tmp_path / "invalid-policy.yaml"
    raw = yaml.safe_load(render_policy())
    raw["required_evidence"] = ["inventory", "not-real"]
    invalid_policy.write_text(yaml.safe_dump(raw), encoding="utf-8")
    with pytest.raises(ValueError, match="unknown required evidence"):
        load_policy_file(invalid_policy)


def test_policy_cli_roundtrip(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    _write_evidence(root, _inventory(tmp_path, _raw_inventory(), "cli"))
    policy_out = root / "mcp-trust-policy.yaml"
    decision_out = root / "mcp-policy-decision.json"

    template = runner.invoke(app, ["mcp-trust", "policy", "template", "--out", str(policy_out)])
    validate = runner.invoke(app, ["mcp-trust", "policy", "validate", str(policy_out)])
    evaluate = runner.invoke(
        app,
        [
            "mcp-trust",
            "policy",
            "evaluate",
            "--out",
            str(decision_out),
            "--policy",
            str(policy_out),
        ],
    )
    explain = runner.invoke(app, ["mcp-trust", "policy", "explain", str(decision_out)])

    assert template.exit_code == 0, template.stdout
    assert validate.exit_code == 0, validate.stdout
    assert evaluate.exit_code == 0, evaluate.stdout
    assert explain.exit_code == 0, explain.stdout
    assert validate_decision_file(decision_out).policy_decision == "mcp_trusted"
    assert (latest_dir(root) / "mcp-policy-decision.json").is_file()


def test_mcp_bom_complete_partial_malformed_and_privacy(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    _write_evidence(root, _inventory(tmp_path, _raw_inventory(), "bom"))
    decision = evaluate_policy(root)
    save_latest(root, "mcp-policy-decision.json", decision.to_public_dict())

    complete = build_bom(root)
    payload = complete.to_public_dict()
    text = json.dumps(payload, sort_keys=True)

    assert complete.bom_status == "complete"
    assert complete.inventory_hash
    assert complete.server_hashes
    assert complete.tool_hashes
    assert "repository_read" in complete.permission_categories
    assert find_raw_mcp_keys(payload) == []
    assert "private-policy" not in text
    assert "Fixture tool metadata" not in text
    assert_mcp_public_artifact(payload, source="mcp-bom.json")

    partial_root = create_repository(tmp_path / "partial")
    init_layout(partial_root)
    save_latest(
        partial_root,
        "normalized-mcp-inventory.json",
        _inventory(tmp_path, _raw_inventory(), "partial").to_public_dict(),
    )
    partial = build_bom(partial_root)
    assert partial.bom_status == "partial"
    assert "auth" in partial.missing_artifacts

    malformed_root = create_repository(tmp_path / "malformed")
    init_layout(malformed_root)
    (latest_dir(malformed_root) / "mcp-auth-posture.json").write_text(
        json.dumps({"schema_version": "3.5", "token": "ghp_PRIVATE"}),
        encoding="utf-8",
    )
    malformed = build_bom(malformed_root)
    assert malformed.bom_status == "invalid"
    assert "auth" in malformed.malformed_artifacts
    assert "ghp_PRIVATE" not in json.dumps(malformed.to_public_dict())


def test_mcp_bom_cli_roundtrip_and_help(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    _write_evidence(root, _inventory(tmp_path, _raw_inventory(), "bom-cli"))
    save_latest(root, "mcp-policy-decision.json", evaluate_policy(root).to_public_dict())
    out = root / "mcp-bom.json"

    build = runner.invoke(app, ["mcp-trust", "mcp-bom", "build", "--out", str(out)])
    validate = runner.invoke(app, ["mcp-trust", "mcp-bom", "validate", str(out)])
    explain = runner.invoke(app, ["mcp-trust", "mcp-bom", "explain", str(out)])
    help_result = runner.invoke(app, ["mcp-trust", "--help"])

    assert build.exit_code == 0, build.stdout
    assert validate.exit_code == 0, validate.stdout
    assert explain.exit_code == 0, explain.stdout
    assert help_result.exit_code == 0, help_result.stdout
    assert "policy" in help_result.stdout
    assert "mcp-bom" in help_result.stdout
    assert validate_bom_file(out).bom_status == "complete"
    assert (latest_dir(root) / "mcp-bom.json").is_file()
