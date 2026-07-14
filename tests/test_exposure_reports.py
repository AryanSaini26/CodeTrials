# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 11: exposure reports, PR comment, and check artifact."""

from __future__ import annotations

from codetrials.exposure.common import find_forbidden_keys
from codetrials.exposure.reports import (
    build_check,
    build_pr_comment,
    build_report,
    render_html,
    render_markdown,
)


def _artifacts(overall: str = "high", proof: str = "exposure_proof_valid") -> dict[str, object]:
    return {
        "graph": {"node_count": 13, "edge_count": 12, "artifact_hash": "h_graph"},
        "paths": {"path_count": 5, "worst_path_risk_bucket": "high"},
        "blast_radius": {"scenario": "compromised-agent", "blast_radius_bucket": "high"},
        "chokepoints": {"top_choke_point_category": "require_mcp_auth", "chokepoint_count": 3},
        "policy": {"direction": "improved", "after_blast_radius_bucket": "medium"},
        "scorecard": {"overall_exposure_bucket": overall, "artifact_hash": "h_score"},
        "remediation": {"action_count": 4},
        "proof": {"proof_status": proof, "evidence_bundle_hash": "h_bundle"},
    }


def test_ready_report() -> None:
    report = build_report(_artifacts())
    assert report["report_status"] == "ready"
    assert report["overall_exposure_bucket"] == "high"
    assert "elevated" in report["executive_summary"].lower()
    assert find_forbidden_keys(report) == []


def test_partial_report_when_missing() -> None:
    report = build_report({"graph": {"node_count": 1}})
    assert report["report_status"] == "partial"
    assert "scorecard" in report["missing_artifacts"]


def test_markdown_and_html_source_free() -> None:
    report = build_report(_artifacts())
    md = render_markdown(report)
    assert md.startswith("# Agentic Exposure Report")
    assert "Blast-radius simulation" in md
    html_text = render_html(report)
    assert "<!doctype html>" in html_text
    assert "Agentic Exposure Report" in html_text


def test_pr_comment() -> None:
    comment = build_pr_comment(build_report(_artifacts()))
    assert "## Agentic Exposure" in comment
    assert "never changes real systems" in comment.lower()


def test_check_conclusions() -> None:
    assert build_check(build_report(_artifacts("high")))["conclusion"] == "action_required"
    assert build_check(build_report(_artifacts("critical")))["conclusion"] == "failure"
    assert build_check(build_report(_artifacts("low")))["conclusion"] == "success"
    assert build_check(build_report(_artifacts(
        "low", proof="exposure_proof_invalid")))["conclusion"] == "neutral"


def test_check_source_free() -> None:
    assert find_forbidden_keys(build_check(build_report(_artifacts()))) == []
