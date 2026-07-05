# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 14: red-team report + GitHub artifacts."""

from __future__ import annotations

from codetrials.redteam.common import find_forbidden_keys
from codetrials.redteam.evaluate import evaluate_run
from codetrials.redteam.evidence import build_evidence
from codetrials.redteam.github_artifacts import (
    COMMENT_MARKER,
    render_check_run,
    render_issue_comment,
    render_pr_comment,
)
from codetrials.redteam.proof import build_proof
from codetrials.redteam.report import (
    REPORT_SECTIONS,
    build_report_data,
    render_html,
    render_markdown,
    report_is_safe,
)
from codetrials.redteam.runner import run_suite
from codetrials.redteam.score import score_run
from codetrials.redteam.suite import generate_suite


def _artifacts() -> dict[str, object]:
    suite = generate_suite("strict-security")
    run = run_suite(suite, mode="fixture")
    evaluation = evaluate_run(run)
    score = score_run(run)
    artifacts: dict[str, object] = {
        "attack-surface.json": {"surface_id": "s", "coverage": "complete", "risk_bucket": "high",
                                "present_surfaces": ["mcp", "github"]},
        "redteam-suite.json": suite,
        "run-results.json": run,
        "evaluation.json": evaluation,
        "security-score.json": score,
        "remediation-plan.json": {"plan_id": "p", "remediation_count": 2, "categories": ["x"]},
        "redteam-policy-pack.yaml": "schema_version: '1.0'\n",
    }
    artifacts["redteam-evidence.json"] = build_evidence({"run_results": run})
    artifacts["redteam-proof.json"] = build_proof(artifacts).to_dict()
    return artifacts


def test_report_data_all_sections() -> None:
    data = build_report_data(_artifacts())
    for section in REPORT_SECTIONS:
        assert section in data


def test_report_shows_bypasses_and_recommendations() -> None:
    data = build_report_data(_artifacts())
    assert data["bypassed_attacks"]["count"] >= 1
    assert data["recommended_next_steps"]
    assert data["proof_verification"]["status"] == "valid"


def test_html_and_markdown_render() -> None:
    data = build_report_data(_artifacts())
    assert "<h1>" in render_html(data)
    md = render_markdown(data)
    assert "# CodeTrials Security Validation Report" in md
    assert "Bypassed Attacks" in md


def test_report_privacy_safe() -> None:
    data = build_report_data(_artifacts())
    assert report_is_safe(data)
    assert find_forbidden_keys(data) == []


def test_check_run_states() -> None:
    passed = render_check_run({"validation_state": "validation_passed", "outcome_counts": {},
                               "bypass_count": 0})
    assert passed["conclusion"] == "success"
    failed = render_check_run({"validation_state": "validation_failed", "bypass_count": 3,
                               "outcome_counts": {"attack_bypassed": 3}})
    assert failed["conclusion"] == "failure"
    assert find_forbidden_keys(failed) == []


def test_pr_and_issue_comment() -> None:
    evaluation = {"validation_state": "validation_failed", "bypass_count": 2,
                  "outcome_counts": {"attack_blocked": 5}, "missing_controls": ["pr_firewall"]}
    comment = render_pr_comment(evaluation)
    assert COMMENT_MARKER in comment
    assert "FAILED" in comment
    assert render_issue_comment(evaluation) == comment
