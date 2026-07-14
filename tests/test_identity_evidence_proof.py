# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 8: identity evidence bundle + signed proof."""

from __future__ import annotations

from codetrials.identity.common import find_forbidden_keys
from codetrials.identity.evidence import build_bundle, explain_bundle, validate_bundle
from codetrials.identity.proof import build_proof, explain_proof, verify_proof


def _complete_artifacts() -> dict[str, object]:
    return {
        "agent-registry.json": {"artifact_hash": "h_reg"},
        "authorization-envelope.json": {"artifact_hash": "h_env"},
        "identity-policy-decision.json": {"artifact_hash": "h_pol"},
        "scope-risk.json": {"artifact_hash": "h_scope"},
    }


def _decision() -> dict[str, object]:
    return {
        "artifact_hash": "h_pol",
        "recommendation": "allow_with_evidence",
        "decision_state": "identity_trusted",
    }


def test_complete_bundle() -> None:
    bundle = build_bundle(_complete_artifacts())
    assert bundle["evidence_status"] == "complete"
    assert bundle["missing_required_artifacts"] == []
    assert "scope-risk.json" in bundle["optional_artifact_hashes"]
    assert validate_bundle(bundle)["valid"] is True
    assert find_forbidden_keys(bundle) == []


def test_insufficient_bundle() -> None:
    bundle = build_bundle({"agent-registry.json": {"artifact_hash": "h"}})
    assert bundle["evidence_status"] == "insufficient"
    assert "authorization-envelope.json" in bundle["missing_required_artifacts"]
    assert "identity-policy-decision.json" in bundle["missing_required_artifacts"]


def test_proof_valid_and_verifies() -> None:
    bundle = build_bundle(_complete_artifacts())
    proof = build_proof(bundle, _decision())
    assert proof["proof_status"] == "identity_proof_valid"
    assert verify_proof(proof) is True
    assert find_forbidden_keys(proof) == []


def test_proof_tamper_fails_verification() -> None:
    proof = build_proof(build_bundle(_complete_artifacts()), _decision())
    tampered = {**proof, "recommendation": "revoke_or_rotate"}
    assert verify_proof(tampered) is False


def test_proof_invalid_when_evidence_incomplete() -> None:
    bundle = build_bundle({"agent-registry.json": {"artifact_hash": "h"}})
    proof = build_proof(bundle, _decision())
    assert proof["proof_status"] == "identity_proof_invalid"
    assert verify_proof(proof) is False
    assert "IDENTITY_PROOF_INVALID" in proof["reason_codes"]


def test_proof_unsigned_fails() -> None:
    proof = build_proof(build_bundle(_complete_artifacts()), _decision())
    assert verify_proof({**proof, "proof_signature": ""}) is False


def test_explain_proof_reports_verified() -> None:
    proof = build_proof(build_bundle(_complete_artifacts()), _decision())
    report = explain_proof(proof)
    assert report["signature_verified"] is True
    assert "proof_does_not_grant_or_revoke_real_access" in report["limitations"]


def test_explains() -> None:
    assert "evidence bundle" in explain_bundle(build_bundle(_complete_artifacts())).lower()
