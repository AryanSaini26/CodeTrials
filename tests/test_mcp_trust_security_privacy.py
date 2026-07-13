# pyright: reportUnknownMemberType=false
"""Phase 21: v3.5 MCP Trust security and privacy hardening."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.mcp_trust.demo_pack import generate_demo_pack
from codetrials.mcp_trust.privacy import (
    assert_mcp_public_artifact,
    check_public_artifact_tree,
    contained_output_path,
    find_raw_mcp_keys,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_mcp_trust_public_artifact_guard_rejects_private_values_and_claims() -> None:
    with pytest.raises(ValueError, match="raw MCP/private keys"):
        assert_mcp_public_artifact({"tool": {"raw_tool_output": "hidden"}}, source="raw.json")
    with pytest.raises(ValueError, match="forbidden private substring"):
        assert_mcp_public_artifact("token=ghp_exampletoken", source="token.txt")
    with pytest.raises(ValueError, match="unsupported public claim"):
        assert_mcp_public_artifact("SOC 2 certified and trusted by customers", source="claim.md")


def test_mcp_trust_privacy_check_passes_generated_demo_pack(tmp_path: Path) -> None:
    pack = generate_demo_pack("trusted-local-github", tmp_path / "demo-pack")

    check = check_public_artifact_tree(pack, label="local_demo")
    payload = check.to_public_dict()

    assert payload["status"] == "passed"
    assert payload["violation_count"] == 0
    assert payload["files_checked"] == len([path for path in pack.rglob("*") if path.is_file()])
    assert find_raw_mcp_keys(payload) == []


def test_mcp_trust_privacy_check_reports_categories_without_secret_values(tmp_path: Path) -> None:
    artifact_dir = tmp_path / "artifacts"
    artifact_dir.mkdir()
    (artifact_dir / "unsafe.json").write_text(
        json.dumps({
            "schema_version": "3.5",
            "url": "https://private.example.invalid/mcp",
            "note": "token=ghp_exampletoken",
        }),
        encoding="utf-8",
    )

    check = check_public_artifact_tree(artifact_dir)
    payload = check.to_public_dict()
    text = json.dumps(payload, sort_keys=True)

    assert payload["status"] == "failed"
    assert payload["violation_count"] == 1
    assert "unsafe.json" in text
    assert "ghp_exampletoken" not in text
    assert "private.example.invalid" not in text
    assert "secret_like_value" in text or "forbidden_private_value" in text


def test_mcp_trust_privacy_check_rejects_symlink_artifacts(tmp_path: Path) -> None:
    artifact_dir = tmp_path / "artifacts"
    artifact_dir.mkdir()
    outside = tmp_path / "outside.json"
    outside.write_text('{"schema_version":"3.5"}', encoding="utf-8")
    (artifact_dir / "escape.json").symlink_to(outside)

    check = check_public_artifact_tree(artifact_dir)
    payload = check.to_public_dict()
    violations = cast("list[dict[str, object]]", payload["violations"])

    assert payload["status"] == "failed"
    assert violations[0]["category"] == "symlink"


def test_mcp_trust_contained_output_path_rejects_escape_and_symlink(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    assert contained_output_path(root, root / "proof.zip") == root / "proof.zip"
    with pytest.raises(ValueError, match="path escapes"):
        contained_output_path(root, tmp_path / "outside.zip")

    symlink_parent = root / "linked"
    symlink_parent.symlink_to(tmp_path)
    with pytest.raises(ValueError, match="path escapes"):
        contained_output_path(root, symlink_parent / "proof.zip")


def test_mcp_trust_privacy_check_cli_pass_and_fail(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    safe_pack = generate_demo_pack("trusted-local-github", tmp_path / "safe-pack")
    unsafe_dir = tmp_path / "unsafe"
    unsafe_dir.mkdir()
    (unsafe_dir / "unsafe.md").write_text("password=hunter2", encoding="utf-8")

    runner.invoke(app, ["mcp-trust", "init"])
    safe_out = root / "safe-privacy.json"
    safe = runner.invoke(
        app,
        ["mcp-trust", "privacy", "check", "--target", str(safe_pack), "--out", str(safe_out)],
    )
    failed = runner.invoke(
        app,
        ["mcp-trust", "privacy", "check", "--target", str(unsafe_dir)],
    )

    assert safe.exit_code == 0, safe.output
    assert safe_out.is_file()
    assert "privacy check passed" in safe.output
    latest = root / ".codetrials" / "mcp-trust" / "latest" / "mcp-trust-privacy-check.json"
    assert latest.is_file()
    assert failed.exit_code == 1
    assert "privacy check failed" in failed.output
    assert "hunter2" not in failed.output


def test_mcp_trust_privacy_boundary_doc_covers_enforcement() -> None:
    text = Path("docs/security/mcp-trust-privacy-boundaries.md").read_text(encoding="utf-8")

    for phrase in (
        "source-free",
        "assert_mcp_public_artifact",
        "codetrials mcp-trust privacy check",
        "records only violation categories",
        "does not perform unauthorized live MCP scanning",
        "readiness and posture signals only",
    ):
        assert phrase in text
