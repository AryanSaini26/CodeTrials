# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 15: identity security and privacy hardening."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from codetrials.identity.demo_fixture import write_demo_pack
from codetrials.identity.privacy import (
    IdentityPrivacyCheck,
    assert_identity_public_artifact,
    check_public_artifact_tree,
    contained_output_path,
    find_raw_identity_keys,
)


def test_guard_rejects_private_values_and_claims() -> None:
    with pytest.raises(ValueError, match="raw identity/private keys"):
        assert_identity_public_artifact({"agent": {"email": "a@b.com"}}, source="raw.json")
    with pytest.raises(ValueError, match="forbidden private substring"):
        assert_identity_public_artifact("token=ghp_exampletoken", source="token.txt")
    with pytest.raises(ValueError, match="unsupported public claim"):
        assert_identity_public_artifact("SOC 2 certified and trusted by", source="claim.md")


def test_find_raw_identity_keys_recurses() -> None:
    hits = find_raw_identity_keys({"a": [{"repo_name": "x"}], "b": {"c": {"token": "y"}}})
    assert "a[0].repo_name" in hits
    assert "b.c.token" in hits


def test_demo_pack_passes_privacy_tree(tmp_path: Path) -> None:
    pack = tmp_path / "pack"
    write_demo_pack(pack, scenario="clean-authorized")
    check = check_public_artifact_tree(pack, label="local_demo")
    payload = check.to_public_dict()
    assert payload["status"] == "passed"
    assert payload["violation_count"] == 0
    assert payload["files_checked"] == len([p for p in pack.rglob("*") if p.is_file()])
    assert find_raw_identity_keys(payload) == []


def test_privacy_tree_reports_violation_categories_only(tmp_path: Path) -> None:
    artifact_dir = tmp_path / "artifacts"
    artifact_dir.mkdir()
    (artifact_dir / "unsafe.json").write_text(
        json.dumps({"schema_version": "1.0", "url": "https://x.invalid", "token": "ghp_abc"}),
        encoding="utf-8")
    check = check_public_artifact_tree(artifact_dir)
    payload = check.to_public_dict()
    assert payload["status"] == "failed"
    assert payload["violation_count"] >= 1
    blob = json.dumps(payload)
    assert "ghp_abc" not in blob
    assert "x.invalid" not in blob


def test_missing_and_symlink_trees(tmp_path: Path) -> None:
    missing = check_public_artifact_tree(tmp_path / "nope")
    assert missing.status == "failed"
    assert missing.violations[0].category == "missing_tree"

    target = tmp_path / "real"
    target.mkdir()
    link = tmp_path / "link"
    link.symlink_to(target)
    linked = check_public_artifact_tree(link)
    assert linked.violations[0].category == "symlink_tree"


def test_contained_output_path_rejects_escape(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    assert contained_output_path(root, root / "ok.json").name == "ok.json"
    with pytest.raises(ValueError, match="escapes managed identity root"):
        contained_output_path(root, tmp_path / "outside.json")


def test_check_is_source_free() -> None:
    check = IdentityPrivacyCheck(status="passed", files_checked=0, violation_count=0,
                                 violations=())
    assert find_raw_identity_keys(check.to_public_dict()) == []
