# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false, reportCallIssue=false
"""Batch 9: Evidence Router export proof."""

from __future__ import annotations

from codetrials.evidence_router import export_proof, finding, normalize, previews, routing
from codetrials.evidence_router.common import find_forbidden_keys
from codetrials.evidence_router.privacy import assert_router_public_artifact


def _artifacts() -> dict[str, object]:
    f = finding.normalize_finding({
        "source_system_category": "control_tower", "finding_category": "risk_drift",
        "severity_bucket": "critical", "proof_status_bucket": "valid"})
    ev = {"routing_evidence_hash": "eh", "coverage_bucket": "high"}
    decision = routing.decide_route(f, "slack-security", evidence=ev)
    return {
        "finding": f,
        "evidence": ev,
        "decision": decision,
        "normalized_event": normalize.to_ocsf(f),
        "preview": previews.preview_slack(f),
    }


def test_export_proof_valid_and_verifies() -> None:
    proof = export_proof.build_export_proof(**_artifacts())
    assert proof["proof_status"] == "route_proof_valid"
    assert export_proof.verify_export_proof(proof)
    assert find_forbidden_keys(proof) == []
    assert_router_public_artifact(proof, source="export-proof.json")


def test_tampering_covered_hash_fails() -> None:
    proof = export_proof.build_export_proof(**_artifacts())
    covered = dict(proof["covered_artifact_hashes"])
    covered["finding_hash"] = "tampered"
    proof["covered_artifact_hashes"] = covered
    assert not export_proof.verify_export_proof(proof)


def test_tampering_signature_fails() -> None:
    proof = export_proof.build_export_proof(**_artifacts())
    proof["proof_signature"] = "0" * 64
    assert not export_proof.verify_export_proof(proof)


def test_missing_required_artifact_invalid() -> None:
    proof = export_proof.build_export_proof(finding=None, decision=None)
    assert proof["proof_status"] == "route_proof_invalid"
    assert not export_proof.verify_export_proof(proof)
    assert proof["missing_required_artifacts"]


def test_privacy_failure_makes_invalid() -> None:
    proof = export_proof.build_export_proof(**_artifacts(), privacy_status="failed")
    assert proof["proof_status"] == "route_proof_invalid"
    assert not export_proof.verify_export_proof(proof)


def test_explain_reports_verification() -> None:
    proof = export_proof.build_export_proof(**_artifacts())
    explained = export_proof.explain_export_proof(proof)
    assert explained["signature_verified"] is True
    assert explained["proof_status"] == "route_proof_valid"
    bad = export_proof.explain_export_proof("nope")
    assert bad["proof_state"] == "invalid"
