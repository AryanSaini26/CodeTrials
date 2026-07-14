# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 10: exposure evidence bundle + signed proof."""

from __future__ import annotations

from codetrials.exposure.common import find_forbidden_keys
from codetrials.exposure.evidence import build_bundle, explain_bundle, validate_bundle
from codetrials.exposure.proof import build_proof, explain_proof, verify_proof


def _complete_artifacts() -> dict[str, object]:
    return {
        "exposure-graph.json": {"artifact_hash": "h_graph"},
        "exposure-scorecard.json": {"artifact_hash": "h_score"},
        "exposure-paths.json": {"artifact_hash": "h_paths"},
        "blast-radius-simulation.json": {"artifact_hash": "h_blast"},
    }


def _scorecard() -> dict[str, object]:
    return {"artifact_hash": "h_score", "overall_exposure_bucket": "high"}


def test_complete_bundle() -> None:
    bundle = build_bundle(_complete_artifacts())
    assert bundle["evidence_status"] == "complete"
    assert bundle["missing_required_artifacts"] == []
    assert "exposure-paths.json" in bundle["optional_artifact_hashes"]
    assert validate_bundle(bundle)["valid"] is True
    assert find_forbidden_keys(bundle) == []


def test_insufficient_bundle() -> None:
    bundle = build_bundle({"exposure-graph.json": {"artifact_hash": "h"}})
    assert bundle["evidence_status"] == "insufficient"
    assert "exposure-scorecard.json" in bundle["missing_required_artifacts"]


def test_proof_valid_and_verifies() -> None:
    proof = build_proof(build_bundle(_complete_artifacts()), _scorecard())
    assert proof["proof_status"] == "exposure_proof_valid"
    assert verify_proof(proof) is True
    assert find_forbidden_keys(proof) == []


def test_proof_tamper_fails() -> None:
    proof = build_proof(build_bundle(_complete_artifacts()), _scorecard())
    tampered = {**proof, "overall_exposure_bucket": "low"}
    assert verify_proof(tampered) is False


def test_proof_invalid_when_incomplete() -> None:
    bundle = build_bundle({"exposure-graph.json": {"artifact_hash": "h"}})
    proof = build_proof(bundle, _scorecard())
    assert proof["proof_status"] == "exposure_proof_invalid"
    assert verify_proof(proof) is False
    assert "EXPOSURE_PROOF_INVALID" in proof["reason_codes"]


def test_proof_unsigned_fails() -> None:
    proof = build_proof(build_bundle(_complete_artifacts()), _scorecard())
    assert verify_proof({**proof, "proof_signature": ""}) is False


def test_explain_proof_reports_verified() -> None:
    proof = build_proof(build_bundle(_complete_artifacts()), _scorecard())
    report = explain_proof(proof)
    assert report["signature_verified"] is True
    assert "proof_does_not_apply_remediation_or_change_real_systems" in report["limitations"]


def test_explain_bundle() -> None:
    assert "evidence bundle" in explain_bundle(build_bundle(_complete_artifacts())).lower()
