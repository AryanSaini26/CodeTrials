# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false
"""Batch 16: Evidence Router security/privacy hardening."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from codetrials.evidence_router import exports, finding, previews
from codetrials.evidence_router.export_proof import build_export_proof, verify_export_proof
from codetrials.evidence_router.privacy import (
    assert_router_public_artifact,
    check_public_artifact_tree,
    contained_output_path,
    find_raw_router_keys,
)


def _finding() -> dict[str, object]:
    return finding.normalize_finding({
        "source_system_category": "control_tower", "finding_category": "risk_drift",
        "severity_bucket": "critical", "proof_status_bucket": "valid"})


@pytest.mark.parametrize("payload", [
    {"webhook_url": "https://hooks.slack.com/services/T/B/x"},
    {"slack_channel_id": "C0123ABCD"},
    {"jira_project_key": "SEC"},
    {"linear_team_id": "team_abc"},
    {"pagerduty_service_id": "PABC123"},
    {"splunk_hec_token": "00000000-0000-0000-0000-000000000000"},
    {"datadog_api_key": "deadbeef"},
    {"elastic_api_key": "abc123"},
    {"raw_payload": {"anything": "here"}},
    {"provider_payload": {"x": 1}},
    {"token": "s3cr3t"},
    {"email": "person@example.com"},
    {"url": "https://internal.example.com"},
    {"file_path": "/etc/passwd"},
])
def test_raw_destination_and_identifier_keys_rejected(payload: dict[str, object]) -> None:
    assert find_raw_router_keys(payload) != [] or _rejected(payload)


def _rejected(payload: object) -> bool:
    try:
        assert_router_public_artifact(payload, source="test")
    except ValueError:
        return True
    return False


@pytest.mark.parametrize("text", [
    "-----BEGIN PRIVATE KEY-----",
    "xoxb-123-456-abc",
    "ghp_0123456789abcdef",
    "https://hooks.slack.com/services/x",
    "arn:aws:iam::123456789012:role/x",
    "AKIAIOSFODNN7EXAMPLE",
])
def test_forbidden_substrings_and_patterns_rejected(text: str) -> None:
    assert _rejected({"note": text})


@pytest.mark.parametrize("claim", [
    "trusted by Fortune 500",
    "SOC 2 certified",
    "guaranteed compliance",
    "in production at BigCo",
    "prevents breaches",
])
def test_fake_claims_rejected(claim: str) -> None:
    assert _rejected({"marketing": claim})


def test_every_preview_and_proof_passes_guard() -> None:
    f = _finding()
    for build in (previews.preview_slack, previews.preview_jira, previews.preview_linear,
                  previews.preview_github_issue, previews.preview_github_check,
                  previews.preview_pagerduty, previews.preview_splunk, previews.preview_elastic,
                  previews.preview_datadog, previews.preview_webhook):
        assert_router_public_artifact(build(f), source="preview")
    proof = build_export_proof(finding=f, decision={"routing_decision_hash": "h",
                                                    "destination_profile": "slack-security"})
    assert_router_public_artifact(proof, source="proof")


def test_exports_never_touch_network_even_when_confirmed() -> None:
    # No transport injected + allow_live: still never executes (records intent only).
    result = exports.export("slack", "security-team", previews.preview_slack(_finding()),
                            confirm=True, allow_live=True)
    assert result["executed"] is False
    # Mocked transport records a delivery attempt but performs no network I/O.
    mocked = exports.export("webhook", "generic", previews.preview_webhook(_finding()),
                            confirm=True, allow_live=True,
                            transport=exports.mock_transport_for("webhook"))
    assert mocked["executed"] is True
    assert "recorded_intent" in mocked


def test_secret_values_never_persisted() -> None:
    result = exports.export("slack", "security-team", previews.preview_slack(_finding()),
                            confirm=True, allow_live=True,
                            transport=exports.mock_transport_for("slack"),
                            env={"CODETRIALS_SLACK_BOT_TOKEN": "xoxb-super-secret-value"})
    assert "xoxb-super-secret-value" not in json.dumps(result)


def test_payload_hash_is_stable_and_verifies() -> None:
    f = _finding()
    a = previews.preview_slack(f)["payload_hash"]
    b = previews.preview_slack(f)["payload_hash"]
    assert a == b
    proof = build_export_proof(finding=f, decision={"routing_decision_hash": "h",
                                                    "destination_profile": "slack-security"})
    assert verify_export_proof(proof)
    proof["covered_artifact_hashes"] = {**proof["covered_artifact_hashes"], "finding_hash": "x"}
    assert not verify_export_proof(proof)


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
    (tmp_path / "clean.json").write_text(json.dumps(_finding()), encoding="utf-8")
    assert check_public_artifact_tree(tmp_path).status == "passed"
    (tmp_path / "leak.json").write_text(
        json.dumps({"webhook_url": "https://hooks.slack.com/x"}), encoding="utf-8")
    result = check_public_artifact_tree(tmp_path)
    assert result.status == "failed"
    assert result.violation_count >= 1
