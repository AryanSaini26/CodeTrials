# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false
"""Batch 10: Buyer-ready assessment reports."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.pilot_appliance import findings as findings_mod
from codetrials.pilot_appliance import reports as reports_mod
from codetrials.pilot_appliance.privacy import assert_pilot_public_artifact

_REPO = Path(__file__).resolve().parents[1]
_SAMPLE = json.loads(
    (_REPO / "fixtures/pilot_appliance/findings/sample-findings.json").read_text())

_BANNED = ("trusted by", "fortune 500", "soc 2 certified", "roi of", "saved $",
           "guaranteed roi", "in production at", "http://", "https://")


def _report(tmp_path: Path) -> dict[str, object]:
    findings = findings_mod.collect_findings(tmp_path, extra=list(_SAMPLE))
    proof = {"proof_status": "assessment_proof_valid"}
    return reports_mod.build_report(
        findings=findings, proof=proof,
        scope={"assessment_hash": "ah", "privacy_profile": "source_free"})


def test_report_source_free_and_has_sections(tmp_path: Path) -> None:
    report = _report(tmp_path)
    assert report["reason_codes"] == ["ASSESSMENT_REPORT_READY"]
    assert report["top_risks"]
    assert_pilot_public_artifact(report, source="assessment-report.json")


def test_report_html_and_markdown_no_fake_claims(tmp_path: Path) -> None:
    report = _report(tmp_path)
    md = reports_mod.render_markdown(report)
    html = reports_mod.render_html(report)
    assert "AI Coding Agent Security Assessment" in md
    assert "What CodeTrials refused to collect" in md
    assert "<h1>" in html
    for banned in _BANNED:
        assert banned not in md.lower(), banned
        assert banned not in html.lower(), banned
    assert_pilot_public_artifact(md, source="assessment-report.md")
    assert_pilot_public_artifact(html, source="assessment-report.html")


def test_executive_summary(tmp_path: Path) -> None:
    summary = reports_mod.build_executive_summary(_report(tmp_path))
    assert summary["proof_status"] == "assessment_proof_valid"
    md = reports_mod.render_executive_markdown(summary)
    html = reports_mod.render_executive_html(summary)
    assert "Executive summary" in md
    for banned in _BANNED:
        assert banned not in md.lower(), banned
        assert banned not in html.lower(), banned
    assert_pilot_public_artifact(md, source="executive-summary.md")
    assert_pilot_public_artifact(html, source="executive-summary.html")


def test_empty_findings_report(tmp_path: Path) -> None:
    report = reports_mod.build_report(findings=findings_mod.collect_findings(tmp_path))
    md = reports_mod.render_markdown(report)
    assert "No findings" in md
    assert report["reason_codes"] == ["ASSESSMENT_REPORT_READY"]


def test_next_step_is_continuous_monitoring(tmp_path: Path) -> None:
    assert _report(tmp_path)["next_step"] == "continuous_monitoring_pilot"
