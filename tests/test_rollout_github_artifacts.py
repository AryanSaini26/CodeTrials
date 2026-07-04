# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 22: GitHub issue/PR comments and check payload are public-safe."""

from __future__ import annotations

from codetrials.rollout.evidence import find_forbidden_keys
from codetrials.rollout.github_artifacts import (
    COMMENT_MARKER,
    render_check,
    render_comment,
    render_issue_comment,
)
from codetrials.rollout.pipeline import build_proof, run_pipeline
from tests.rollout_fixtures import org_evidence, scenario_evidence


def test_comment_has_marker_and_verification() -> None:
    artifacts = run_pipeline(org_evidence())
    proof = build_proof(artifacts)
    comment = render_comment(artifacts, proof)
    assert COMMENT_MARKER in comment
    assert "rollout proof verify" in comment
    assert comment == render_issue_comment(artifacts, proof)


def test_check_payload_conclusion_and_privacy() -> None:
    artifacts = run_pipeline(scenario_evidence("incident-linked-agent-rollout"))
    proof = build_proof(artifacts)
    check = render_check(artifacts, proof)
    assert check["conclusion"] in {"success", "neutral", "action_required", "failure"}
    assert find_forbidden_keys(check) == []
