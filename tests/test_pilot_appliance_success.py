# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false, reportPrivateUsage=false, reportAttributeAccessIssue=false
"""Batch 12: Pilot success metrics and renewal proposal."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.pilot_appliance import findings as findings_mod
from codetrials.pilot_appliance import success as success_mod
from codetrials.pilot_appliance.privacy import assert_pilot_public_artifact

_REPO = Path(__file__).resolve().parents[1]
_SAMPLE = json.loads(
    (_REPO / "fixtures/pilot_appliance/findings/sample-findings.json").read_text())

_BANNED = ("roi of", "saved $", "guaranteed roi", "increased revenue", "millions in revenue",
           "trusted by", "soc 2 certified", "http://", "https://")


def _metrics(tmp_path: Path) -> dict[str, object]:
    findings = findings_mod.collect_findings(tmp_path, extra=list(_SAMPLE))
    return success_mod.build_success_metrics(
        findings=findings,
        review_summary={"reviewed_count": 2},
        connection_plan={"connector_count": 11, "required_missing_count": 0,
                         "optional_missing_count": 3},
        run={"state": "assessment_complete"},
        proof={"proof_status": "assessment_proof_valid"})


def test_metrics_source_free_and_bucketed(tmp_path: Path) -> None:
    metrics = _metrics(tmp_path)
    assert set(metrics["metrics"]) >= set(success_mod._METRIC_NAMES)
    for value in metrics["metrics"].values():
        assert isinstance(value, str)
    assert_pilot_public_artifact(metrics, source="pilot-success-metrics.json")


def test_renewal_signal_and_state(tmp_path: Path) -> None:
    metrics = _metrics(tmp_path)
    assert metrics["metrics"]["renewal_signal_bucket"] == "strong"
    assert metrics["success_state"] == "renewal_candidate"


def test_no_fake_roi_in_metrics(tmp_path: Path) -> None:
    text = json.dumps(_metrics(tmp_path)).lower()
    for banned in _BANNED:
        assert banned not in text, banned


def test_renewal_proposal_source_free(tmp_path: Path) -> None:
    proposal = success_mod.build_renewal_proposal(_metrics(tmp_path))
    assert "renewal proposal" in proposal.lower()
    assert "continuous monitoring" in proposal.lower()
    lowered = proposal.lower()
    for banned in _BANNED:
        assert banned not in lowered, banned
    assert_pilot_public_artifact(proposal, source="continuous-monitoring-proposal.md")


def test_success_summary_html_source_free(tmp_path: Path) -> None:
    document = success_mod.render_success_html(_metrics(tmp_path))
    assert "Pilot success summary" in document
    for banned in _BANNED:
        assert banned not in document.lower(), banned
    assert_pilot_public_artifact(document, source="pilot-success-summary.html")


def test_weak_signal_without_proof(tmp_path: Path) -> None:
    metrics = success_mod.build_success_metrics(
        findings=findings_mod.collect_findings(tmp_path, extra=list(_SAMPLE)),
        proof={"proof_status": "assessment_proof_invalid"})
    assert metrics["metrics"]["renewal_signal_bucket"] == "weak"
