# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 9: Control Tower evidence bundle + signed proof."""

from __future__ import annotations

from codetrials.control_tower.common import find_forbidden_keys
from codetrials.control_tower.evidence import build_bundle, explain_bundle, validate_bundle
from codetrials.control_tower.proof import build_proof, explain_proof, verify_proof


def _complete_artifacts() -> dict[str, object]:
    return {
        "posture-snapshot.json": {"artifact_hash": "h_snap"},
        "risk-drift.json": {"artifact_hash": "h_drift"},
        "control-validation-status.json": {"artifact_hash": "h_ctrl"},
        "policy-slo-status.json": {"artifact_hash": "h_slo"},
        "triage-plan.json": {"artifact_hash": "h_triage"},
    }


def _snapshot() -> dict[str, object]:
    return {"snapshot_hash": "h_snap", "overall_risk_bucket": "high"}


def test_complete_bundle() -> None:
    bundle = build_bundle(_complete_artifacts())
    assert bundle["evidence_status"] == "complete"
    assert bundle["missing_required_artifacts"] == []
    assert "triage-plan.json" in bundle["optional_artifact_hashes"]
    assert validate_bundle(bundle)["valid"] is True
    assert find_forbidden_keys(bundle) == []


def test_insufficient_bundle() -> None:
    bundle = build_bundle({"posture-snapshot.json": {"artifact_hash": "h"}})
    assert bundle["evidence_status"] == "insufficient"
    assert "policy-slo-status.json" in bundle["missing_required_artifacts"]


def test_proof_valid_and_verifies() -> None:
    proof = build_proof(build_bundle(_complete_artifacts()), _snapshot())
    assert proof["proof_status"] == "control_tower_proof_valid"
    assert verify_proof(proof) is True
    assert find_forbidden_keys(proof) == []


def test_proof_tamper_fails() -> None:
    proof = build_proof(build_bundle(_complete_artifacts()), _snapshot())
    tampered = {**proof, "overall_risk_bucket": "low"}
    assert verify_proof(tampered) is False


def test_proof_invalid_when_incomplete() -> None:
    bundle = build_bundle({"posture-snapshot.json": {"artifact_hash": "h"}})
    proof = build_proof(bundle, _snapshot())
    assert proof["proof_status"] == "control_tower_proof_invalid"
    assert verify_proof(proof) is False
    assert "CONTROL_TOWER_PROOF_INVALID" in proof["reason_codes"]


def test_proof_unsigned_fails() -> None:
    proof = build_proof(build_bundle(_complete_artifacts()), _snapshot())
    assert verify_proof({**proof, "proof_signature": ""}) is False


def test_explain_proof_reports_verified() -> None:
    proof = build_proof(build_bundle(_complete_artifacts()), _snapshot())
    report = explain_proof(proof)
    assert report["signature_verified"] is True
    assert "proof_does_not_export_alerts_tickets_or_remediate_real_systems" in report["limitations"]


def test_explain_bundle() -> None:
    assert "evidence bundle" in explain_bundle(build_bundle(_complete_artifacts())).lower()
