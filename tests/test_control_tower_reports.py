# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 10: Control Tower reports, PR comment, and check artifact."""

from __future__ import annotations

from codetrials.control_tower.common import find_forbidden_keys
from codetrials.control_tower.reports import (
    build_check,
    build_pr_comment,
    build_report,
    render_html,
    render_markdown,
)


def _artifacts(worst_drift: str = "high", breached: str = "0",
               proof: str = "control_tower_proof_valid") -> dict[str, object]:
    return {
        "snapshot": {"overall_risk_bucket": "high", "evidence_freshness_bucket": "fresh"},
        "drift": {"worst_drift_severity_bucket": worst_drift, "drift_count": 2},
        "controls": {"passing_count": 12, "failing_count": 1},
        "slo": {"met_count": 8, "breached_count": breached},
        "trends": {"risk_direction": "risk_worsened"},
        "triage": {"top_priority_bucket": "high", "item_count": 3},
        "mobilization": {"action_count": 4},
        "alert": {"severity_bucket": "high"},
        "ticket": {"priority_bucket": "high"},
        "proof": {"proof_status": proof, "evidence_bundle_hash": "h_bundle"},
    }


def test_ready_report() -> None:
    report = build_report(_artifacts())
    assert report["report_status"] == "ready"
    assert "posture worsened" in report["executive_summary"].lower()
    assert find_forbidden_keys(report) == []


def test_partial_report_when_missing() -> None:
    report = build_report({"snapshot": {"overall_risk_bucket": "low"}})
    assert report["report_status"] == "partial"
    assert "drift" in report["missing_artifacts"]


def test_markdown_and_html_source_free() -> None:
    report = build_report(_artifacts())
    md = render_markdown(report)
    assert md.startswith("# Control Tower Report")
    assert "Risk drift" in md
    html_text = render_html(report)
    assert "<!doctype html>" in html_text
    assert "Control Tower Report" in html_text


def test_pr_comment() -> None:
    comment = build_pr_comment(build_report(_artifacts()))
    assert "## Control Tower" in comment
    assert "dry-run and confirm-gated" in comment.lower()


def test_check_conclusions() -> None:
    assert build_check(build_report(_artifacts("high")))["conclusion"] == "action_required"
    assert build_check(build_report(_artifacts("critical")))["conclusion"] == "failure"
    assert build_check(build_report(_artifacts(breached="2")))["conclusion"] == "failure"
    assert build_check(build_report(_artifacts("low")))["conclusion"] == "success"
    assert build_check(build_report(_artifacts(
        "low", proof="control_tower_proof_invalid")))["conclusion"] == "neutral"


def test_check_source_free() -> None:
    assert find_forbidden_keys(build_check(build_report(_artifacts()))) == []


def test_no_fake_claims() -> None:
    import json
    blob = json.dumps(build_report(_artifacts())).lower()
    for banned in ("fortune 500", "trusted by", "guaranteed compliance", "in production at"):
        assert banned not in blob
