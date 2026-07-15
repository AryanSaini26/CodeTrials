# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false
"""Batch 7: Assessment findings collection and review workflow."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.pilot_appliance import findings as findings_mod
from codetrials.pilot_appliance import review as review_mod
from codetrials.pilot_appliance.privacy import assert_pilot_public_artifact, find_raw_pilot_keys

_REPO = Path(__file__).resolve().parents[1]
_SAMPLE = json.loads(
    (_REPO / "fixtures/pilot_appliance/findings/sample-findings.json").read_text())


def test_collect_from_extra_source_free(tmp_path: Path) -> None:
    result = findings_mod.collect_findings(tmp_path, extra=list(_SAMPLE))
    assert result["finding_count"] == 3
    assert result["top_priority_bucket"] == "critical"
    assert findings_mod.validate_findings(result)["valid"]
    assert_pilot_public_artifact(result, source="assessment-findings.json")
    assert find_raw_pilot_keys(result) == []


def test_dedupe_by_hash_and_category(tmp_path: Path) -> None:
    doubled = list(_SAMPLE) + list(_SAMPLE)
    result = findings_mod.collect_findings(tmp_path, extra=doubled)
    assert result["finding_count"] == 3


def test_priority_escalates_on_invalid_proof(tmp_path: Path) -> None:
    result = findings_mod.collect_findings(tmp_path, extra=[
        {"source_system_category": "change", "finding_category": "agentic_change_without_proof",
         "severity_bucket": "low", "proof_status_bucket": "invalid"}])
    assert result["findings"][0]["priority_bucket"] == "critical"


def test_empty_findings(tmp_path: Path) -> None:
    result = findings_mod.collect_findings(tmp_path)
    assert result["finding_count"] == 0
    assert result["reason_codes"] == ["ASSESSMENT_FINDINGS_EMPTY"]


def test_collect_derives_from_run(tmp_path: Path) -> None:
    run = {"modules": [
        {"module_category": "control_tower", "run_status_bucket": "ran",
         "proof_status_bucket": "valid"},
        {"module_category": "evidence_router", "run_status_bucket": "ran",
         "proof_status_bucket": "invalid"}]}
    result = findings_mod.collect_findings(tmp_path, run=run)
    assert result["finding_count"] == 2
    categories = {f["finding_category"] for f in result["findings"]}
    assert "proof_failure" in categories


def test_review_workflow_dry_run_then_confirm(tmp_path: Path) -> None:
    findings = findings_mod.collect_findings(tmp_path, extra=list(_SAMPLE))
    state = review_mod.build_review_state(findings)
    assert state["review_count"] == 3
    assert_pilot_public_artifact(state, source="finding-review-state.json")
    fhash = str(findings["findings"][0]["finding_hash"])
    dry = review_mod.update_review(state, fhash, "needs_fix")
    assert dry["executed"] is False
    confirmed = review_mod.update_review(state, fhash, "needs_fix", confirm=True)
    assert confirmed["executed"] is True
    updated = confirmed["state"]
    target = next(r for r in updated["reviews"] if r["finding_hash"] == fhash)
    assert target["review_status_bucket"] == "needs_fix"


def test_review_summary(tmp_path: Path) -> None:
    findings = findings_mod.collect_findings(tmp_path, extra=list(_SAMPLE))
    state = review_mod.build_review_state(findings)
    fhash = str(findings["findings"][0]["finding_hash"])
    confirmed = review_mod.update_review(state, fhash, "fixed", confirm=True)
    summary = review_mod.review_summary(confirmed["state"])
    assert summary["reviewed_count"] == 1
    assert summary["status_counts"]["fixed"] == 1
    assert_pilot_public_artifact(summary, source="finding-review-summary.json")


def test_review_rejects_raw_notes_via_bucketing(tmp_path: Path) -> None:
    # Only note categories are accepted; an arbitrary note category collapses to "none".
    findings = findings_mod.collect_findings(tmp_path, extra=list(_SAMPLE))
    state = review_mod.build_review_state(findings)
    fhash = str(findings["findings"][0]["finding_hash"])
    result = review_mod.update_review(
        state, fhash, "triaged", note_category="raw note text here", confirm=True)
    target = next(r for r in result["state"]["reviews"] if r["finding_hash"] == fhash)
    assert target["review_note_category"] == "none"
