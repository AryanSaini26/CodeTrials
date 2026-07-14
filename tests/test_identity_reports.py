# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 9: identity reports, PR comment, and check artifact."""

from __future__ import annotations

from codetrials.identity.common import find_forbidden_keys
from codetrials.identity.reports import (
    build_check,
    build_pr_comment,
    build_report,
    render_html,
    render_markdown,
)


def _artifacts(recommendation: str = "allow_with_evidence",
               proof_status: str = "identity_proof_valid") -> dict[str, object]:
    return {
        "registry": {"agent_count": 3},
        "envelope": {
            "task_scope_bucket": "moderate", "tool_scope_bucket": "write_limited",
            "time_window_bucket": "short", "approval_status_bucket": "approved"},
        "scope": {"worst_risk_bucket": "low", "finding_count": 0},
        "temporal": {"validity_bucket": "valid"},
        "delegation": {"recursive_risk_count": 0, "overbroad_count": 0},
        "policy": {"recommendation": recommendation, "decision_state": "identity_trusted"},
        "proof": {"proof_status": proof_status, "evidence_bundle_hash": "h_bundle"},
    }


def test_ready_report() -> None:
    report = build_report(_artifacts())
    assert report["report_status"] == "ready"
    assert report["recommendation"] == "allow_with_evidence"
    assert "authorized" in report["executive_summary"].lower()
    assert find_forbidden_keys(report) == []


def test_partial_report_when_missing() -> None:
    report = build_report({"registry": {"agent_count": 1}})
    assert report["report_status"] == "partial"
    assert "envelope" in report["missing_artifacts"]
    assert "policy" in report["missing_artifacts"]


def test_markdown_and_html_source_free() -> None:
    report = build_report(_artifacts())
    md = render_markdown(report)
    assert md.startswith("# Agent Identity Authorization Report")
    html_text = render_html(report)
    assert "<!doctype html>" in html_text
    assert "Agent Identity Authorization Report" in html_text


def test_pr_comment() -> None:
    comment = build_pr_comment(build_report(_artifacts()))
    assert "## Agent Identity Authorization" in comment
    assert "never grants or revokes real access" in comment.lower()


def test_check_success() -> None:
    check = build_check(build_report(_artifacts()))
    assert check["conclusion"] == "success"
    assert find_forbidden_keys(check) == []


def test_check_failure_on_deny() -> None:
    check = build_check(build_report(_artifacts("deny_until_fixed")))
    assert check["conclusion"] == "failure"


def test_check_action_required_on_approval() -> None:
    check = build_check(build_report(_artifacts("require_human_approval")))
    assert check["conclusion"] == "action_required"


def test_check_neutral_when_proof_invalid() -> None:
    check = build_check(build_report(_artifacts(proof_status="identity_proof_invalid")))
    assert check["conclusion"] == "neutral"
