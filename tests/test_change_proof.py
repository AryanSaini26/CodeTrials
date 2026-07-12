# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 10: change assurance proof."""

from __future__ import annotations

from pathlib import Path

from codetrials.change.common import find_forbidden_keys
from codetrials.change.proof import (
    REQUIRED_ARTIFACTS,
    build_proof,
    bundle_proof,
    explain_proof,
    missing_required,
    proof_from_dict,
    verify_proof,
)


def _artifacts() -> dict[str, object]:
    return {
        "change-record.json": {"change_hash": "c"},
        "scanner-evidence.json": {"scanner_count": 5},
        "agentic-context.json": {"linked_area_count": 4},
        "coactive-change-risk.json": {"coactive_changes_present": False},
        "change-policy-decision.json": {"recommendation": "require_human_review",
                                        "decision_state": "change_requires_review"},
        "change-evidence-bundle.json": {"recommendation": "require_human_review"},
        "agentic-change-provenance.json": {"slsa_certified": False},
        "change-assurance-report.html": "<html></html>",
    }


def test_proof_generates_and_verifies() -> None:
    proof = build_proof(_artifacts())
    assert verify_proof(proof) is True
    assert proof.recommendation == "require_human_review"
    assert proof.proof_id.startswith("ctchgpf_")
    assert find_forbidden_keys(proof.to_dict()) == []
    assert "valid" in explain_proof(proof)


def test_tampering_any_artifact_fails() -> None:
    proof = build_proof(_artifacts())
    for field in ("change_record_hash", "policy_decision_hash", "evidence_bundle_hash",
                  "provenance_export_hash"):
        tampered = proof.to_dict()
        tampered[field] = "deadbeef"
        assert verify_proof(proof_from_dict(tampered)) is False


def test_missing_signature_and_required() -> None:
    proof = build_proof(_artifacts())
    unsigned = proof.to_dict()
    unsigned["signature"] = ""
    assert verify_proof(proof_from_dict(unsigned)) is False
    assert set(missing_required({})) == set(REQUIRED_ARTIFACTS)
    assert missing_required(_artifacts()) == []


def test_proof_bundle(tmp_path: Path) -> None:
    proof = build_proof(_artifacts())
    out = bundle_proof(proof, tmp_path / "bundle.zip")
    assert out.is_file()
