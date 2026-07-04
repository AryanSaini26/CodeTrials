# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 25: GitHub artifacts."""

from __future__ import annotations

from codetrials.workgraph.common import find_forbidden_keys
from codetrials.workgraph.github_artifacts import (
    COMMENT_MARKER,
    render_check,
    render_issue_comment,
    render_pr_body,
    render_pr_comment,
)
from codetrials.workgraph.pipeline import build_proof
from tests.workgraph_fixtures import artifacts


def test_comment_and_check() -> None:
    arts = artifacts("payment")
    proof = build_proof(arts)
    comment = render_pr_comment(arts, proof)
    assert COMMENT_MARKER in comment
    assert "workgraph proof verify" in comment
    assert comment == render_issue_comment(arts, proof)
    assert "WorkGraph" in render_pr_body(arts, proof)
    check = render_check(arts, proof)
    assert check["conclusion"] in {"success", "neutral", "action_required", "failure"}
    assert find_forbidden_keys(check) == []
