# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 27-29: evidence bundle, proof, and report."""

from __future__ import annotations

import dataclasses
from pathlib import Path

from codetrials.adr.common import find_forbidden_keys
from codetrials.adr.evidence import (
    build_evidence,
    bundle_evidence,
    missing_required,
    verify_evidence_bundle,
)
from codetrials.adr.proof import build_proof, proof_from_dict, verify_proof
from codetrials.adr.report import build_report_data, render_html, render_markdown, report_is_safe


def _artifacts() -> dict[str, object]:
    return {
        "telemetry_manifest": {"sources_present": 3},
        "agent_sessions": {"session_count": 1},
        "detection_results": {"detection_total": 2},
        "incidents": {"incident_count": 1},
    }


def _proof_artifacts() -> dict[str, object]:
    return {
        "telemetry-manifest.json": {"sources_present": 3, "sources_total": 13},
        "agent-sessions.json": {"session_count": 1, "sessions": [
            {"public_safe_summary": "session_risky_001: t",
             "signals": ["secret_to_network_flow"]}]},
        "detection-results.json": {
            "detection_total": 1, "overall_session_state": "session_critical"},
        "correlation-graph.json": {"cluster_count": 1},
        "adr-incidents.json": {"incident_count": 1, "incidents": [
            {"incident_category": "secret_exfiltration_attempt", "severity": "critical"}]},
        "risk-score.json": {"overall_risk_bucket": "critical"},
        "response-plan.json": {"recommended_actions": [{"action": "revoke_credential"}]},
        "response-result.json": {"state": "incident_response_applied"},
        "adr-evidence.json": {"evidence_id": "ctadrev_x"},
    }


# --- evidence ---------------------------------------------------------------

def test_evidence_manifest_built() -> None:
    evidence = build_evidence(_artifacts())
    assert evidence["kind"] == "adr_evidence"
    assert "telemetry_manifest" in evidence["present_slots"]
    assert find_forbidden_keys(evidence) == []


def test_evidence_missing_required() -> None:
    assert "detection_results" in missing_required({"telemetry_manifest": {}})


def test_evidence_bundle_verify(tmp_path: Path) -> None:
    evidence = build_evidence(_artifacts())
    path = bundle_evidence(evidence, tmp_path / "e.zip")
    assert verify_evidence_bundle(path)["valid"] is True


def test_evidence_bundle_tamper_fails(tmp_path: Path) -> None:
    evidence = build_evidence(_artifacts())
    evidence["evidence_id"] = "ctadrev_tampered"
    path = bundle_evidence(evidence, tmp_path / "e.zip")
    assert verify_evidence_bundle(path)["valid"] is False


def test_evidence_missing_bundle(tmp_path: Path) -> None:
    assert verify_evidence_bundle(tmp_path / "nope.zip")["valid"] is False


# --- proof ------------------------------------------------------------------

def test_proof_valid() -> None:
    proof = build_proof(_proof_artifacts())
    assert verify_proof(proof)
    assert proof.incident_state == "incident_created"


def test_proof_tampered_detections_fails() -> None:
    proof = build_proof(_proof_artifacts())
    tampered = dataclasses.replace(proof, detections_hash="deadbeef")
    assert not verify_proof(tampered)


def test_proof_tampered_incident_fails() -> None:
    proof = build_proof(_proof_artifacts())
    tampered = dataclasses.replace(proof, incidents_hash="deadbeef")
    assert not verify_proof(tampered)


def test_proof_tampered_response_result_fails() -> None:
    proof = build_proof(_proof_artifacts())
    tampered = dataclasses.replace(proof, response_result_hash="deadbeef")
    assert not verify_proof(tampered)


def test_proof_round_trip_and_safe() -> None:
    proof = build_proof(_proof_artifacts())
    restored = proof_from_dict(proof.to_dict())
    assert verify_proof(restored)
    assert find_forbidden_keys(proof.to_dict()) == []


# --- report -----------------------------------------------------------------

def test_report_data_and_privacy() -> None:
    data = build_report_data(_proof_artifacts())
    assert data["incident_count"] == 1
    assert data["overall_risk_bucket"] == "critical"
    assert "secret_exfiltration_attempt" in data["control_gaps"]
    assert report_is_safe(data)


def test_report_html_and_markdown() -> None:
    data = build_report_data(_proof_artifacts())
    html = render_html(data)
    md = render_markdown(data)
    assert "Agent Detection" in html
    assert "Executive summary" in md
    assert "session_risky_001" in md
    assert "password" not in (html + md).lower()


def test_report_proof_verification() -> None:
    artifacts = _proof_artifacts()
    proof = build_proof(artifacts)
    artifacts["adr-proof.json"] = proof.to_dict()
    data = build_report_data(artifacts)
    assert data["proof_valid"] is True
