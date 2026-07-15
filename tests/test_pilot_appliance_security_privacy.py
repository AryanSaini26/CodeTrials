# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false
"""Batch 17: Pilot appliance + assessment security/privacy hardening."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from codetrials.pilot_appliance import lifecycle as lifecycle_mod
from codetrials.pilot_appliance.compose import validate_compose, validate_env_template
from codetrials.pilot_appliance.privacy import (
    assert_pilot_public_artifact,
    check_public_artifact_tree,
    contained_output_path,
    find_raw_pilot_keys,
)


def _rejected(payload: object) -> bool:
    try:
        assert_pilot_public_artifact(payload, source="test")
    except ValueError:
        return True
    return False


@pytest.mark.parametrize("payload", [
    {"connector_payload": {"raw": 1}},
    {"provider_payload": {"x": 1}},
    {"webhook_url": "https://hooks.slack.com/x"},
    {"slack_channel_id": "C0123ABCD"},
    {"jira_project_key": "SEC"},
    {"pagerduty_service_id": "PABC"},
    {"customer_name": "Acme"},
    {"review_note": "raw reviewer note"},
    {"email": "person@example.com"},
    {"username": "octocat"},
    {"repo_name": "org/repo"},
    {"url": "https://internal.example.com"},
    {"file_path": "/etc/passwd"},
    {"token": "s3cr3t"},
    {"private_key_value": "-----BEGIN KEY-----"},
])
def test_raw_and_connector_keys_rejected(payload: dict[str, object]) -> None:
    assert find_raw_pilot_keys(payload) != [] or _rejected(payload)


@pytest.mark.parametrize("text", [
    "-----BEGIN PRIVATE KEY-----",
    "ghp_0123456789abcdef",
    "xoxb-1-2-abc",
    "https://internal.example.com",
    "arn:aws:iam::123456789012:role/x",
    "AKIAIOSFODNN7EXAMPLE",
])
def test_forbidden_substrings_and_patterns(text: str) -> None:
    assert _rejected({"note": text})


@pytest.mark.parametrize("claim", [
    "trusted by Fortune 500",
    "SOC 2 certified",
    "guaranteed compliance",
    "in production at BigCo",
    "guaranteed ROI of 300%",
    "saved $1,000,000",
    "increased revenue",
])
def test_fake_roi_compliance_customer_claims_rejected(claim: str) -> None:
    assert _rejected({"marketing": claim})


def test_lifecycle_confirm_gate_and_no_process_io() -> None:
    for action in ("start", "stop", "reset"):
        dry = lifecycle_mod.lifecycle(action)
        assert dry["executed"] is False and dry["mode"] == "dry_run"
        confirmed = lifecycle_mod.lifecycle(action, confirm=True)
        assert confirmed["executed"] is False  # default plan runner performs no process I/O
    mocked = lifecycle_mod.lifecycle(
        "start", confirm=True, runner=lifecycle_mod.mock_runner("m"))
    assert mocked["executed"] is True


def test_reset_is_destructive_and_gated() -> None:
    assert lifecycle_mod.lifecycle("reset")["destructive"] is True


def test_compose_and_env_reject_embedded_secrets() -> None:
    from codetrials.pilot_appliance.compose import generate_compose

    ok, errors = validate_compose(
        generate_compose().replace('CODETRIALS_SOURCE_FREE_MODE: "true"',
                                   "GITHUB_TOKEN: ghp_realvalue1234567"))
    assert not ok and errors
    ok2, _ = validate_env_template("SECRET_TOKEN=longsecretvalue123\n")
    assert not ok2


def test_path_containment_rejects_escape_and_symlink(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    assert contained_output_path(root, root / "a.json") == (root / "a.json").resolve()
    with pytest.raises(ValueError):
        contained_output_path(root, tmp_path / "escape.json")
    link = root / "link"
    link.symlink_to(tmp_path)
    with pytest.raises(ValueError):
        contained_output_path(root, link / "x.json")


def test_tree_scanner_flags_injected_violation(tmp_path: Path) -> None:
    (tmp_path / "clean.json").write_text(json.dumps({"risk_bucket": "high"}), encoding="utf-8")
    assert check_public_artifact_tree(tmp_path).status == "passed"
    (tmp_path / "leak.json").write_text(
        json.dumps({"webhook_url": "https://hooks.slack.com/x"}), encoding="utf-8")
    result = check_public_artifact_tree(tmp_path)
    assert result.status == "failed"
    assert result.violation_count >= 1


def test_safe_artifact_passes() -> None:
    safe = {"schema_version": "1.0", "risk_bucket": "critical", "finding_hash": "abc",
            "reason_codes": ["ASSESSMENT_PROOF_VALID"], "proof_signature": "sig"}
    assert_pilot_public_artifact(safe, source="safe.json")
