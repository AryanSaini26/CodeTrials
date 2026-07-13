# pyright: reportUnknownMemberType=false
"""Batch 8: v3.5 MCP Trust evidence bundles and signed proofs."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.mcp_trust.attestation import generate_fixture_attestation
from codetrials.mcp_trust.auth import assess_auth_inventory, assess_oauth_inventory
from codetrials.mcp_trust.bom import build_bom
from codetrials.mcp_trust.evidence import build_evidence_bundle, validate_evidence_file
from codetrials.mcp_trust.inventory import McpInventoryArtifact, ingest_fixture
from codetrials.mcp_trust.permissions import analyze_permission_inventory
from codetrials.mcp_trust.policy import evaluate_policy
from codetrials.mcp_trust.privacy import assert_mcp_public_artifact, find_raw_mcp_keys
from codetrials.mcp_trust.proof import (
    build_proof,
    validate_proof_file,
    verify_proof,
    verify_proof_file,
)
from codetrials.mcp_trust.risk import compare_inventory_drift, scan_descriptor_inventory
from codetrials.mcp_trust.store import init_layout, latest_dir, save_latest
from tests.git_helpers import create_repository

runner = CliRunner()


def _raw_inventory(
    *,
    label: str = "fixture mcp proof",
    transport: str = "stdio",
    auth: str = "required",
    permissions: list[str] | None = None,
) -> dict[str, object]:
    return {
        "label": label,
        "server": {
            "name": "private-proof.example.internal",
            "url": "https://private-proof.example.internal/mcp",
            "category": "code-hosting",
            "transport": transport,
            "auth": auth,
            "permissions": permissions if permissions is not None else ["repository-read"],
            "capability_attestation": "attested",
        },
        "tools": [
            {
                "name": "fixture_tool",
                "category": "repository-read",
                "description": "Fixture metadata that must not persist.",
                "parameters": {"state": "string"},
                "permissions": permissions if permissions is not None else ["repository-read"],
            }
        ],
    }


def _inventory(tmp_path: Path, raw: dict[str, object], name: str) -> McpInventoryArtifact:
    fixture = tmp_path / f"{name}.json"
    fixture.write_text(json.dumps(raw), encoding="utf-8")
    return ingest_fixture(fixture)


def _write_complete_latest(repo_root: Path, inventory: McpInventoryArtifact) -> None:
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
        "tool-drift-risk.json",
        compare_inventory_drift(inventory, inventory).to_public_dict(),
    )
    save_latest(
        repo_root,
        "tool-permission-risk.json",
        analyze_permission_inventory(inventory).to_public_dict(),
    )
    save_latest(
        repo_root,
        "capability-attestation.json",
        generate_fixture_attestation().to_public_dict(),
    )
    save_latest(repo_root, "mcp-policy-decision.json", evaluate_policy(repo_root).to_public_dict())
    save_latest(repo_root, "mcp-bom.json", build_bom(repo_root).to_public_dict())


def test_evidence_bundle_complete_partial_malformed_and_privacy(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    _write_complete_latest(root, _inventory(tmp_path, _raw_inventory(), "complete"))

    complete = build_evidence_bundle(root)
    payload = complete.to_public_dict()
    text = json.dumps(payload, sort_keys=True)

    assert complete.evidence_status == "complete"
    assert "inventory" in complete.required_artifact_hashes
    assert find_raw_mcp_keys(payload) == []
    assert "private-proof" not in text
    assert "Fixture metadata" not in text
    assert_mcp_public_artifact(payload, source="mcp-trust-evidence-bundle.json")

    partial_root = create_repository(tmp_path / "partial")
    init_layout(partial_root)
    partial = build_evidence_bundle(partial_root)
    assert partial.evidence_status == "partial"
    assert "inventory" in partial.missing_required_artifacts

    malformed_root = create_repository(tmp_path / "malformed")
    init_layout(malformed_root)
    (latest_dir(malformed_root) / "mcp-auth-posture.json").write_text(
        json.dumps({"schema_version": "3.5", "token": "ghp_PRIVATE"}),
        encoding="utf-8",
    )
    malformed = build_evidence_bundle(malformed_root)
    assert malformed.evidence_status == "invalid"
    assert "auth" in malformed.malformed_artifacts
    assert "ghp_PRIVATE" not in json.dumps(malformed.to_public_dict())


def test_signed_proof_verifies_and_detects_latest_artifact_tampering(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    inventory = _inventory(tmp_path, _raw_inventory(), "proof")
    _write_complete_latest(root, inventory)
    evidence = build_evidence_bundle(root)
    save_latest(root, "mcp-trust-evidence-bundle.json", evidence.to_public_dict())

    proof = build_proof(root)
    proof_file = root / "mcp-trust-proof.json"
    proof_file.write_text(json.dumps(proof.to_public_dict()), encoding="utf-8")

    assert proof.proof_status == "mcp_proof_valid"
    assert verify_proof(proof, repo_root=root)
    assert verify_proof_file(proof_file, repo_root=root)

    changed = _inventory(
        tmp_path,
        _raw_inventory(label="changed", permissions=["filesystem-access"]),
        "changed",
    )
    save_latest(root, "mcp-auth-posture.json", assess_auth_inventory(changed).to_public_dict())
    assert not verify_proof(proof, repo_root=root)


def test_missing_required_evidence_produces_invalid_proof(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    init_layout(root)
    evidence = build_evidence_bundle(root)
    save_latest(root, "mcp-trust-evidence-bundle.json", evidence.to_public_dict())

    proof = build_proof(root)

    assert proof.proof_status == "mcp_proof_invalid"
    assert not verify_proof(proof, repo_root=root)
    assert "MCP_PROOF_INVALID" in proof.reason_codes


def test_evidence_and_proof_cli_roundtrip_with_bundle(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    _write_complete_latest(root, _inventory(tmp_path, _raw_inventory(), "cli"))
    evidence_out = root / "mcp-trust-evidence-bundle.json"
    proof_out = root / "mcp-trust-proof.json"
    bundle_out = root / "mcp-trust-proof-bundle.zip"

    evidence_build = runner.invoke(
        app,
        ["mcp-trust", "evidence", "build", "--out", str(evidence_out)],
    )
    evidence_validate = runner.invoke(app, ["mcp-trust", "evidence", "validate", str(evidence_out)])
    evidence_explain = runner.invoke(app, ["mcp-trust", "evidence", "explain", str(evidence_out)])
    proof_latest = runner.invoke(app, ["mcp-trust", "proof", "latest", "--out", str(proof_out)])
    proof_verify = runner.invoke(app, ["mcp-trust", "proof", "verify", str(proof_out)])
    proof_explain = runner.invoke(app, ["mcp-trust", "proof", "explain", str(proof_out)])
    bundle = runner.invoke(
        app,
        ["mcp-trust", "proof", "bundle", "latest", "--out", str(bundle_out)],
    )

    assert evidence_build.exit_code == 0, evidence_build.stdout
    assert evidence_validate.exit_code == 0, evidence_validate.stdout
    assert evidence_explain.exit_code == 0, evidence_explain.stdout
    assert proof_latest.exit_code == 0, proof_latest.stdout
    assert proof_verify.exit_code == 0, proof_verify.stdout
    assert proof_explain.exit_code == 0, proof_explain.stdout
    assert bundle.exit_code == 0, bundle.stdout
    assert validate_evidence_file(evidence_out).evidence_status == "complete"
    assert validate_proof_file(proof_out).proof_status == "mcp_proof_valid"
    assert (latest_dir(root) / "mcp-trust-proof.json").is_file()
    with zipfile.ZipFile(bundle_out) as archive:
        assert "manifest.json" in archive.namelist()
        assert "mcp-trust-proof.json" in archive.namelist()
