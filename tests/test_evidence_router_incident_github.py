# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false
"""Batch 8: Evidence Router incident-response and GitHub previews."""

from __future__ import annotations

from codetrials.evidence_router import finding, previews
from codetrials.evidence_router.common import find_forbidden_keys
from codetrials.evidence_router.privacy import assert_router_public_artifact, find_raw_router_keys


def _finding(**over: object) -> dict[str, object]:
    base: dict[str, object] = {
        "source_system_category": "adr", "finding_category": "adr_incident",
        "severity_bucket": "critical", "proof_status_bucket": "valid"}
    base.update(over)
    return finding.normalize_finding(base)


def test_pagerduty_and_handoff_source_free() -> None:
    for build in (previews.preview_pagerduty, previews.preview_incident_handoff):
        preview = build(_finding())
        assert preview["reason_code"] == "ROUTER_PAGERDUTY_PREVIEW_READY"
        assert preview["destination_category"] == "incident_response"
        assert preview["evidence_hashes"]
        assert find_forbidden_keys(preview) == []
        assert find_raw_router_keys(preview) == []
        assert_router_public_artifact(preview, source="preview.json")
        assert previews.validate_preview(preview)["valid"]


def test_pagerduty_urgency_and_response_mapping() -> None:
    crit = previews.preview_pagerduty(_finding(finding_category="critical_exposure_path"))
    assert crit["urgency_bucket"] == "high"
    assert crit["recommended_response_category"] == "contain_and_reduce_scope"
    low = previews.preview_pagerduty(_finding(severity_bucket="low"))
    assert low["urgency_bucket"] == "low"


def test_github_check_conclusion_scales() -> None:
    fail = previews.preview_github_check(
        _finding(finding_category="proof_failure", proof_status_bucket="invalid"))
    assert fail["conclusion"] == "failure"
    ok = previews.preview_github_check(
        _finding(finding_category="risk_drift", severity_bucket="low", proof_status_bucket="valid"))
    assert ok["conclusion"] == "success"
    assert find_forbidden_keys(fail) == []
    assert previews.validate_preview(fail)["valid"]


def test_github_pr_comment_is_source_free_markdown() -> None:
    comment = previews.render_github_pr_comment(_finding())
    assert comment.startswith("## CodeTrials Evidence Router")
    assert "ROUTER_GITHUB_PREVIEW_READY" in comment
    lowered = comment.lower()
    for banned in ("http://", "https://", "ghp_", "xoxb-", "hooks.slack.com", ".atlassian.net"):
        assert banned not in lowered, banned
    assert_router_public_artifact(comment, source="github-pr-comment.md")
