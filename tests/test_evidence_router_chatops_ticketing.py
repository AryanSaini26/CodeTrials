# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false
"""Batch 7: Evidence Router ChatOps and ticketing previews."""

from __future__ import annotations

import json

from codetrials.evidence_router import finding, previews
from codetrials.evidence_router.common import find_forbidden_keys
from codetrials.evidence_router.privacy import assert_router_public_artifact, find_raw_router_keys


def _finding(**over: object) -> dict[str, object]:
    base: dict[str, object] = {
        "source_system_category": "control_tower", "finding_category": "risk_drift",
        "severity_bucket": "critical", "proof_status_bucket": "valid"}
    base.update(over)
    return finding.normalize_finding(base)


_BUILDERS = (
    previews.preview_slack, previews.preview_chatops_generic, previews.preview_jira,
    previews.preview_linear, previews.preview_github_issue)


def test_all_previews_source_free_and_valid() -> None:
    f = _finding()
    for build in _BUILDERS:
        preview = build(f)
        assert preview["payload_hash"]
        assert find_forbidden_keys(preview) == []
        assert find_raw_router_keys(preview) == []
        assert_router_public_artifact(preview, source="preview.json")
        assert previews.validate_preview(preview)["valid"]


def test_slack_has_blocks_and_text_fallback() -> None:
    preview = previews.preview_slack(_finding())
    assert isinstance(preview["blocks"], list) and preview["blocks"]
    assert isinstance(preview["text"], str) and preview["text"]
    assert preview["reason_code"] == "ROUTER_SLACK_PREVIEW_READY"
    categories = [b.get("block_category") for b in preview["blocks"]]
    assert "proof_status" in categories
    assert "source_free_note" in categories


def test_tickets_have_remediation_and_acceptance_criteria() -> None:
    for build, reason in ((previews.preview_jira, "ROUTER_JIRA_PREVIEW_READY"),
                          (previews.preview_linear, "ROUTER_LINEAR_PREVIEW_READY"),
                          (previews.preview_github_issue, "ROUTER_GITHUB_PREVIEW_READY")):
        preview = build(_finding(finding_category="overbroad_credential"))
        assert preview["reason_code"] == reason
        assert preview["recommended_remediation_category"] == "rotate_credential"
        assert preview["acceptance_criteria"]
        assert preview["evidence_hashes"]


def test_previews_never_leak_destinations() -> None:
    f = _finding()
    banned = ("https://", "http://", "hooks.slack.com", "xoxb-", "ghp_", ".atlassian.net",
              "bearer ", "api_key=")
    for build in _BUILDERS:
        text = json.dumps(build(f)).lower()
        for token in banned:
            assert token not in text, token


def test_insufficient_evidence_and_proof_invalid_states() -> None:
    proof_invalid = previews.preview_slack(
        _finding(proof_status_bucket="invalid", finding_category="proof_failure"))
    assert proof_invalid["severity_bucket"] == "critical"
    low = previews.preview_jira(_finding(severity_bucket="low", priority_bucket="low"))
    assert low["severity_bucket"] == "low"
