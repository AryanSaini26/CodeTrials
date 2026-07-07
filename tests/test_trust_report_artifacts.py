# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 23-24: buyer-ready trust report and GitHub artifacts."""

from __future__ import annotations

from codetrials.trust.github_artifacts import (
    COMMENT_MARKER,
    render_check_run,
    render_issue_comment,
    render_pr_comment,
)
from codetrials.trust.proof import build_proof
from codetrials.trust.report import (
    REPORT_SECTIONS,
    build_report_data,
    render_html,
    render_markdown,
    report_is_safe,
)


def _artifacts() -> dict[str, object]:
    return {
        "evidence-index.json": {"evidence_count": 6, "valid_proofs": 5},
        "governance-inventory.json": {"present_count": 12, "category_count": 17},
        "control-evaluation.json": {"status_counts": {"satisfied": 15, "missing": 6}},
        "framework-map.json": {"framework_id": "iso-42001", "state": "trust_framework_gap"},
        "evidence-freshness.json": {"overall_bucket": "fresh"},
        "trust-score.json": {"overall_bucket": "medium", "confidence": "medium"},
        "gap-analysis.json": {"gap_count": 2, "gaps": [
            {"gap_category": "missing_dataflow_rule"}, {"gap_category": "stale_evidence"}]},
    }


# --- report -----------------------------------------------------------------

def test_report_data_and_privacy() -> None:
    data = build_report_data(_artifacts())
    assert data["trust_score_bucket"] == "medium"
    assert data["gap_count"] == 2
    assert report_is_safe(data)
    assert len(REPORT_SECTIONS) == 14


def test_report_html_and_markdown_no_claims() -> None:
    data = build_report_data(_artifacts())
    html = render_html(data)
    md = render_markdown(data)
    assert "Governance Report" in html
    assert "not a certification" in html.lower()
    assert "not a certification" in md.lower()
    assert "missing_dataflow_rule" in md


def test_report_proof_verification() -> None:
    artifacts = dict(_artifacts())
    artifacts["control-evaluation.json"] = {"results": [], "status_counts": {}}
    artifacts["trust-score.json"] = {"overall_bucket": "medium", "state": "trust_score_medium"}
    proof = build_proof(artifacts)
    artifacts["trust-proof.json"] = proof.to_dict()
    data = build_report_data(artifacts)
    assert data["proof_valid"] is True


# --- github artifacts -------------------------------------------------------

def test_pr_and_issue_comments() -> None:
    score = {"overall_bucket": "low", "confidence": "medium"}
    gaps = {"gap_count": 4}
    pr = render_pr_comment(score, gaps)
    assert COMMENT_MARKER in pr
    assert "FAIL" in pr
    assert "not a certification" in pr.lower()
    assert COMMENT_MARKER in render_issue_comment(score, gaps)


def test_check_run_states() -> None:
    assert render_check_run({"overall_bucket": "high"}, {})["conclusion"] == "success"
    assert render_check_run({"overall_bucket": "low"}, {})["conclusion"] == "failure"
    warn = render_check_run({"overall_bucket": "medium"}, {"gap_count": 1})
    assert warn["state"] == "warn"
