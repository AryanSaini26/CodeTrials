# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Snapshot tests for AgentOps GitHub artifacts (Phase 18)."""

from __future__ import annotations

from codetrials.agentops.github_artifacts import (
    COMMENT_MARKER,
    ISSUE_COMMENT_MARKER,
    render_check,
    render_comment,
    render_issue_comment,
)

_MONITOR = {"decision": "monitor_pause", "signals": ["ci_file_touched", "test_skip_added"],
            "confidence": "medium", "reason_codes": ["EARLY_WARNING_CI_TOUCH",
                                                     "EARLY_WARNING_TEST_WEAKENING"]}
_INTERVENTION = {"action": "pause", "requires_confirmation": True}
_ROUTING = {"decision": "route_to_fallback", "preferred_agent": "claude-code",
            "fallback_agent": "codex", "required_guardrails": ["pr_firewall"],
            "task_category": "bugfix"}
_SHADOW = {"observed_agent": "claude-code", "recommended_agent": "codex"}


def test_pr_comment_has_marker_and_headline() -> None:
    comment = render_comment(monitor=_MONITOR, intervention=_INTERVENTION, routing=_ROUTING,
                             shadow=_SHADOW)
    assert comment.startswith(COMMENT_MARKER)
    assert "PAUSE AGENT RUN" in comment
    assert "ci_file_touched" in comment
    assert "codetrials agentops proof verify" in comment


def test_pr_comment_block_headline() -> None:
    comment = render_comment(
        monitor={"decision": "monitor_block", "signals": [], "confidence": "high"},
        intervention={"action": "block"})
    assert "BLOCK AGENT RUN" in comment


def test_pr_check_conclusions() -> None:
    pause = render_check(monitor=_MONITOR, intervention=_INTERVENTION)
    assert pause["conclusion"] == "action_required"
    assert pause["name"] == "CodeTrials AgentOps"
    ok = render_check(monitor={"decision": "monitor_continue"}, intervention={"action": "continue"})
    assert ok["conclusion"] == "success"
    blocked = render_check(monitor={"decision": "monitor_block"}, intervention={"action": "block"})
    assert blocked["conclusion"] == "failure"


def test_issue_comment() -> None:
    comment = render_issue_comment(routing=_ROUTING, task_category="bugfix")
    assert comment.startswith(ISSUE_COMMENT_MARKER)
    assert "route_to_fallback" in comment
    assert "claude-code" in comment
    assert "not a global ranking" in comment


def test_artifacts_public_safe() -> None:
    comment = render_comment(monitor=_MONITOR, intervention=_INTERVENTION, routing=_ROUTING)
    issue = render_issue_comment(routing=_ROUTING)
    check_summary = str(render_check(monitor=_MONITOR, intervention=_INTERVENTION))
    for forbidden in ("/Users/", "orders.py", "prompt", "diff --git", "https://github.com"):
        assert forbidden not in comment
        assert forbidden not in issue
        assert forbidden not in check_summary
