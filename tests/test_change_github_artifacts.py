# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 11: change GitHub PR comment + check artifacts."""

from __future__ import annotations

import pytest

from codetrials.change.common import find_forbidden_keys
from codetrials.change.github_artifacts import (
    COMMENT_MARKER,
    build_summary,
    render_check_run,
    render_pr_comment,
)


def _summary(recommendation: str) -> dict[str, object]:
    return build_summary({
        "change-policy-decision.json": {
            "recommendation": recommendation, "confidence_bucket": "medium",
            "review_signals": ["mcp_tool_risk"], "blocking_signals": ["adr_critical_incident"],
            "insufficient_reasons": ["scanner_evidence_missing"],
            "dimensions": {"gateway_decision": "approval_required"}},
        "scanner-evidence.json": {"overall_status_bucket": "warning",
                                  "highest_severity_bucket": "medium"},
        "agentic-context.json": {"mcp_posture_bucket": "high", "adr_detection_bucket": "none",
                                 "trust_gap_bucket": "none"},
        "coactive-change-risk.json": {"overall_conflict_risk_bucket": "low"},
        "change-record.json": {"change_hash": "c", "pr_hash": "p", "agent_category": "claude_code"},
        "change-assurance-proof.json": {"proof_id": "x"},
    })


@pytest.mark.parametrize(
    ("recommendation", "conclusion"),
    [
        ("approve_with_evidence", "success"),
        ("require_human_review", "action_required"),
        ("block_until_fixed", "failure"),
        ("insufficient_evidence", "neutral"),
    ],
)
def test_conclusion_mapping(recommendation: str, conclusion: str) -> None:
    check = render_check_run(_summary(recommendation))
    assert check["conclusion"] == conclusion
    assert find_forbidden_keys(check) == []


def test_pr_comment_sections_and_privacy() -> None:
    pr = render_pr_comment(_summary("require_human_review"))
    assert COMMENT_MARKER in pr
    for section in ("Why", "Evidence summary", "Scanner evidence", "Privacy note", "Limitations"):
        assert section in pr
    assert "does not run" in pr or "does not\nrun" in pr
    lowered = pr.lower()
    for banned in ("fortune 500", "trusted by", "in production at"):
        assert banned not in lowered


def test_pr_comment_shows_recommendation() -> None:
    assert "block_until_fixed" in render_pr_comment(_summary("block_until_fixed"))
