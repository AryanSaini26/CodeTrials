# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 23: GitHub artifacts."""

from __future__ import annotations

from codetrials.gateway.demo_fixture import build_demo_fixture
from codetrials.gateway.github_artifacts import COMMENT_MARKER, render_check, render_pr_comment


def test_pr_comment_and_check() -> None:
    artifacts = build_demo_fixture("blocked-secret-exfiltration").artifacts
    comment = render_pr_comment(artifacts)
    assert COMMENT_MARKER in comment
    assert "BLOCKED TOOL CALL" in comment
    check = render_check(artifacts)
    assert check["conclusion"] == "failure"
