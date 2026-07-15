# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 16: Control Tower security and privacy hardening."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from codetrials.control_tower.demo_fixture import write_demo_pack
from codetrials.control_tower.mobilization import apply_plan, build_plan
from codetrials.control_tower.privacy import (
    ControlTowerPrivacyCheck,
    assert_control_tower_public_artifact,
    check_public_artifact_tree,
    contained_output_path,
    find_raw_control_tower_keys,
)


def test_guard_rejects_destinations_and_claims() -> None:
    with pytest.raises(ValueError, match="raw Control Tower/private keys"):
        assert_control_tower_public_artifact(
            {"alert": {"webhook_url": "x"}}, source="raw.json")
    with pytest.raises(ValueError, match="forbidden private substring"):
        assert_control_tower_public_artifact("token=ghp_exampletoken", source="t.txt")
    with pytest.raises(ValueError, match="unsupported public claim"):
        assert_control_tower_public_artifact("SOC 2 certified and trusted by", source="c.md")


def test_guard_rejects_webhook_and_cloud_id() -> None:
    with pytest.raises(ValueError, match="raw destination or cloud/IAM identifier"):
        assert_control_tower_public_artifact(
            "posted to https://hooks.slack.com/services/x", source="a.txt")
    with pytest.raises(ValueError, match="raw destination or cloud/IAM identifier"):
        assert_control_tower_public_artifact("arn:aws:iam::123456789012:role/x", source="i.txt")


def test_find_raw_keys_recurses() -> None:
    hits = find_raw_control_tower_keys(
        {"a": [{"slack_channel": "x"}], "b": {"c": {"pagerduty_routing_key": "y"}}})
    assert "a[0].slack_channel" in hits
    assert "b.c.pagerduty_routing_key" in hits


def test_demo_pack_passes_privacy_tree(tmp_path: Path) -> None:
    pack = tmp_path / "pack"
    write_demo_pack(pack, scenario="control-tower-default")
    check = check_public_artifact_tree(pack, label="local_demo")
    payload = check.to_public_dict()
    assert payload["status"] == "passed", payload["violations"]
    assert payload["violation_count"] == 0
    assert find_raw_control_tower_keys(payload) == []


def test_privacy_tree_reports_categories_only(tmp_path: Path) -> None:
    artifact_dir = tmp_path / "artifacts"
    artifact_dir.mkdir()
    (artifact_dir / "unsafe.json").write_text(
        json.dumps({"schema_version": "1.0", "webhook_url": "https://hooks.slack.com/x",
                    "token": "ghp_abc"}),
        encoding="utf-8")
    payload = check_public_artifact_tree(artifact_dir).to_public_dict()
    assert payload["status"] == "failed"
    blob = json.dumps(payload)
    assert "ghp_abc" not in blob
    assert "hooks.slack.com" not in blob


def test_missing_and_symlink_trees(tmp_path: Path) -> None:
    missing = check_public_artifact_tree(tmp_path / "nope")
    assert missing.status == "failed"
    assert missing.violations[0].category == "missing_tree"

    target = tmp_path / "real"
    target.mkdir()
    link = tmp_path / "link"
    link.symlink_to(target)
    assert check_public_artifact_tree(link).violations[0].category == "symlink_tree"


def test_contained_output_path_rejects_escape(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    assert contained_output_path(root, root / "ok.json").name == "ok.json"
    with pytest.raises(ValueError, match="escapes managed Control Tower root"):
        contained_output_path(root, tmp_path / "outside.json")


def test_remediation_confirm_gate_never_executes_live() -> None:
    plan = build_plan({"items": [
        {"signal_category": "new_proof_failure", "priority_bucket": "critical"}]})
    assert apply_plan(plan)["executed"] is False
    result = apply_plan(plan, confirmed=True, allow_live=True)
    assert result["executed"] is False
    assert result["dry_run"] is True


def test_check_is_source_free() -> None:
    check = ControlTowerPrivacyCheck(
        status="passed", files_checked=0, violation_count=0, violations=())
    assert find_raw_control_tower_keys(check.to_public_dict()) == []
