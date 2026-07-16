# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false, reportPrivateUsage=false
"""Batch 6: Evidence manifest, signed proof, tamper suite, standalone verifier."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from codetrials.contracts import accountability, proof
from codetrials.contracts.privacy import assert_contract_public_artifact, find_raw_contract_keys


def _run() -> dict[str, object]:
    return {
        "contract_version_hash": "cv1",
        "compiled_plan_hash": "cp1",
        "result_hash": "r1",
        "previous_run_hash": "none",
        "contract_status": "at_risk",
        "objective_results": [
            {"objective_id": "CT-AUTH-001", "status": "met", "evidence_hashes": ["e1"],
             "remediation_required": False},
            {"objective_id": "CT-MCP-001", "status": "breached", "evidence_hashes": ["e2"],
             "remediation_required": True}],
    }


def _proof() -> dict[str, object]:
    remediation = accountability.build_remediation_plan(_run())
    manifest = proof.build_manifest(run=_run(), remediation_state=remediation)
    return proof.build_proof(manifest)


def test_manifest_source_free() -> None:
    manifest = proof.build_manifest(run=_run())
    assert manifest["manifest_hash"]
    assert manifest["objective_result_hashes"]
    assert "e1" in manifest["source_artifact_hashes"]
    assert find_raw_contract_keys(manifest) == []
    assert_contract_public_artifact(manifest, source="evidence-manifest.json")


def test_proof_valid_and_verifies() -> None:
    signed = _proof()
    assert signed["proof_status"] == "valid"
    assert proof.verify_proof(signed)
    assert proof.is_contract_proof(signed)
    assert_contract_public_artifact(signed, source="contract-proof.json")


@pytest.mark.parametrize("field", [
    "manifest_hash", "result_hash", "contract_version_hash", "contract_status", "proof_signature"])
def test_tamper_any_field_fails(field: str) -> None:
    signed = _proof()
    signed[field] = "tampered"
    assert not proof.verify_proof(signed)


def test_tamper_covered_hash_fails() -> None:
    signed = _proof()
    signed["covered_hashes"] = {**signed["covered_hashes"], "result_hash": "x"}
    assert not proof.verify_proof(signed)


def test_missing_required_makes_invalid() -> None:
    manifest = {"label": "local_demo"}  # no manifest_hash / result_hash
    signed = proof.build_proof(manifest)
    assert signed["proof_status"] == "invalid"
    assert not proof.verify_proof(signed)


def test_explain_reports_verification() -> None:
    explained = proof.explain_proof(_proof())
    assert explained["signature_verified"] is True
    assert proof.explain_proof("nope")["proof_state"] == "invalid"


def test_standalone_verifier_offline(tmp_path: Path) -> None:
    from codetrials.external_verify import _verify_artifact

    path = tmp_path / "contract-proof.json"
    path.write_text(json.dumps(_proof()), encoding="utf-8")
    result = _verify_artifact(path)
    assert result.ok is True
    assert result.artifact_type == "codetrials-assurance-contract-proof"
    # tampered proof fails offline verification
    tampered = _proof()
    tampered["proof_signature"] = "0" * 64
    path.write_text(json.dumps(tampered), encoding="utf-8")
    assert _verify_artifact(path).ok is False
