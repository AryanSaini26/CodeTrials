# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 14: change assurance demo pack."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.change.common import find_forbidden_keys
from codetrials.change.demo_pack import DEMO_FILES, generate_demo_pack


def test_demo_pack_generates_all_files(tmp_path: Path) -> None:
    out = generate_demo_pack("mcp-network-tool-review", tmp_path / "demo")
    for name in DEMO_FILES:
        assert (out / name).is_file(), name


def test_demo_pack_is_source_free_and_honest(tmp_path: Path) -> None:
    out = generate_demo_pack("clean-approved", tmp_path / "demo")
    readme = (out / "README.md").read_text(encoding="utf-8").lower()
    assert "local_demo" in readme
    for banned in ("fortune 500", "trusted by", "revenue", "in production at"):
        assert banned not in readme
    proof = json.loads((out / "change-assurance-proof.json").read_text(encoding="utf-8"))
    assert find_forbidden_keys(proof) == []
    record = json.loads((out / "change-record.json").read_text(encoding="utf-8"))
    assert find_forbidden_keys(record) == []


def test_demo_pack_pr_comment_and_check(tmp_path: Path) -> None:
    out = generate_demo_pack("scanner-critical-blocked", tmp_path / "demo")
    pr = (out / "change-pr-comment.md").read_text(encoding="utf-8")
    assert "block_until_fixed" in pr
    check = json.loads((out / "change-check.json").read_text(encoding="utf-8"))
    assert check["conclusion"] == "failure"


def test_demo_scripts_and_checklist(tmp_path: Path) -> None:
    out = generate_demo_pack("clean-approved", tmp_path / "demo")
    assert "3-minute" in (out / "demo-script-3min.md").read_text(encoding="utf-8")
    assert "screenshot" in (out / "screenshot-checklist.md").read_text(encoding="utf-8").lower()
    ten = (out / "demo-script-10min.md").read_text(encoding="utf-8").lower()
    assert "complement" in ten or "does not\nrun" in ten or "does not run" in ten
