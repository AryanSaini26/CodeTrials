# pyright: reportUnknownMemberType=false
"""Batch 9: v3.5 MCP Trust reports and PR/check artifacts."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.mcp_trust.attestation import generate_fixture_attestation
from codetrials.mcp_trust.auth import assess_auth_inventory, assess_oauth_inventory
from codetrials.mcp_trust.bom import build_bom
from codetrials.mcp_trust.evidence import build_evidence_bundle
from codetrials.mcp_trust.inventory import McpInventoryArtifact, ingest_fixture
from codetrials.mcp_trust.permissions import analyze_permission_inventory
from codetrials.mcp_trust.policy import evaluate_policy
from codetrials.mcp_trust.privacy import assert_mcp_public_artifact, find_raw_mcp_keys
from codetrials.mcp_trust.proof import build_proof
from codetrials.mcp_trust.report import (
    build_check_artifact,
    build_pr_comment,
    build_report_model,
    render_html_report,
    render_markdown_report,
)
from codetrials.mcp_trust.risk import compare_inventory_drift, scan_descriptor_inventory
from codetrials.mcp_trust.store import init_layout, latest_dir, save_latest
from tests.git_helpers import create_repository

runner = CliRunner()


def _raw_inventory(
    *,
    label: str = "fixture mcp report",
    transport: str = "stdio",
    auth: str = "required",
    permissions: list[str] | None = None,
) -> dict[str, object]:
    return {
        "label": label,
        "server": {
            "name": "private-report.example.internal",
            "url": "https://private-report.example.internal/mcp",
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
                "description": "Fixture report metadata that must not persist.",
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
    evidence = build_evidence_bundle(repo_root)
    save_latest(repo_root, "mcp-trust-evidence-bundle.json", evidence.to_public_dict())
    save_latest(repo_root, "mcp-trust-proof.json", build_proof(repo_root).to_public_dict())


def test_report_model_html_markdown_pr_comment_and_check_are_source_free(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    _write_complete_latest(root, _inventory(tmp_path, _raw_inventory(), "report"))

    report = build_report_model(root)
    markdown = render_markdown_report(report)
    html = render_html_report(report)
    pr_comment = build_pr_comment(root)
    check = build_check_artifact(root)
    combined = "\n".join([json.dumps(report.to_public_dict()), markdown, html, pr_comment])

    assert report.report_status == "ready"
    assert report.policy_summary["policy_decision"] == "mcp_trusted"
    assert check.conclusion == "success"
    assert find_raw_mcp_keys(report.to_public_dict()) == []
    assert "private-report" not in combined
    assert "Fixture report metadata" not in combined
    assert "MCP Trust Report" in markdown
    assert "<html>" in html
    assert "MCP Trust Summary" in pr_comment
    assert_mcp_public_artifact(report.to_public_dict(), source="mcp-trust-report.json")
    assert_mcp_public_artifact(check.to_public_dict(), source="mcp-trust-check.json")


def test_report_artifacts_handle_partial_latest_evidence(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    init_layout(root)

    report = build_report_model(root)
    check = build_check_artifact(root)

    assert report.report_status == "partial"
    assert "inventory" in report.missing_artifacts
    assert check.conclusion == "neutral"


def test_report_pr_comment_and_check_cli_roundtrip(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    _write_complete_latest(root, _inventory(tmp_path, _raw_inventory(), "cli"))
    html_out = root / "mcp-trust-report.html"
    md_out = root / "mcp-trust-report.md"
    comment_out = root / "mcp-trust-pr-comment.md"
    check_out = root / "mcp-trust-check.json"

    html_result = runner.invoke(app, ["mcp-trust", "report", "--out", str(html_out)])
    md_result = runner.invoke(
        app,
        ["mcp-trust", "report", "--format", "markdown", "--out", str(md_out)],
    )
    comment_result = runner.invoke(
        app,
        ["mcp-trust", "pr-comment", "latest", "--out", str(comment_out)],
    )
    check_result = runner.invoke(
        app,
        ["mcp-trust", "check", "latest", "--out", str(check_out)],
    )
    help_result = runner.invoke(app, ["mcp-trust", "--help"])

    assert html_result.exit_code == 0, html_result.stdout
    assert md_result.exit_code == 0, md_result.stdout
    assert comment_result.exit_code == 0, comment_result.stdout
    assert check_result.exit_code == 0, check_result.stdout
    assert help_result.exit_code == 0, help_result.stdout
    assert "pr-comment" in help_result.stdout
    assert "check" in help_result.stdout
    assert "MCP Trust Report" in md_out.read_text(encoding="utf-8")
    assert "MCP Trust Summary" in comment_out.read_text(encoding="utf-8")
    assert json.loads(check_out.read_text(encoding="utf-8"))["conclusion"] == "success"
    assert (latest_dir(root) / "mcp-trust-report.html").is_file()
    assert (latest_dir(root) / "mcp-trust-report.md").is_file()
    assert (latest_dir(root) / "mcp-trust-pr-comment.md").is_file()
    assert (latest_dir(root) / "mcp-trust-check.json").is_file()
