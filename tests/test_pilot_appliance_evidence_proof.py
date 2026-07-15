# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false
"""Batch 9: Assessment evidence bundle and signed proof."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.pilot_appliance import proof as proof_mod
from codetrials.pilot_appliance.privacy import (
    assert_pilot_public_artifact,
    check_public_artifact_tree,
)


def _complete_artifacts() -> dict[str, object]:
    return {
        "assessment-run.json": {"assessment_run_hash": "runhash", "state": "assessment_complete"},
        "assessment-findings.json": {"findings_hash": "findhash", "finding_count": 3},
        "assessment-scope.yaml": "scope: x\n",
        "connection-plan.json": {"connection_plan_hash": "planhash"},
        "remediation-roadmap.md": "# roadmap\n",
    }


def test_bundle_complete_and_proof_valid() -> None:
    bundle = proof_mod.build_bundle(_complete_artifacts())
    assert bundle["evidence_status"] == "complete"
    proof = proof_mod.build_proof(bundle)
    assert proof["proof_status"] == "assessment_proof_valid"
    assert proof_mod.verify_proof(proof)
    assert_pilot_public_artifact(proof, source="assessment-proof.json")


def test_bundle_incomplete_without_required() -> None:
    bundle = proof_mod.build_bundle({"assessment-scope.yaml": "scope: x\n"})
    assert bundle["evidence_status"] == "incomplete"
    assert bundle["missing_required_artifacts"]
    proof = proof_mod.build_proof(bundle)
    assert not proof_mod.verify_proof(proof)


def test_tampering_covered_hash_fails() -> None:
    proof = proof_mod.build_proof(proof_mod.build_bundle(_complete_artifacts()))
    proof["covered_artifact_hashes"] = {**proof["covered_artifact_hashes"], "run": "tampered"}
    assert not proof_mod.verify_proof(proof)


def test_tampering_signature_fails() -> None:
    proof = proof_mod.build_proof(proof_mod.build_bundle(_complete_artifacts()))
    proof["proof_signature"] = "0" * 64
    assert not proof_mod.verify_proof(proof)


def test_explain_reports_verification() -> None:
    proof = proof_mod.build_proof(proof_mod.build_bundle(_complete_artifacts()))
    explained = proof_mod.explain_proof(proof)
    assert explained["signature_verified"] is True
    assert proof_mod.explain_proof("nope")["proof_state"] == "invalid"


def test_evidence_package_directory_source_free(tmp_path: Path) -> None:
    bundle = proof_mod.build_bundle(_complete_artifacts())
    proof = proof_mod.build_proof(bundle)
    out = proof_mod.build_evidence_package(bundle, proof, tmp_path / "package")
    assert (out / "assessment-evidence-bundle.json").is_file()
    assert (out / "assessment-proof.json").is_file()
    assert (out / "README.md").is_file()
    assert check_public_artifact_tree(out).status == "passed"


def test_evidence_package_zip(tmp_path: Path) -> None:
    bundle = proof_mod.build_bundle(_complete_artifacts())
    proof = proof_mod.build_proof(bundle)
    out = proof_mod.build_evidence_package(bundle, proof, tmp_path / "pkg.zip")
    assert out.is_file()
    assert out.suffix == ".zip"


def test_downstream_hashes_covered() -> None:
    artifacts = _complete_artifacts()
    artifacts["security_review_package_hash"] = "srhash"
    artifacts["success_summary_hash"] = "sshash"
    artifacts["renewal_proposal_hash"] = "rphash"
    bundle = proof_mod.build_bundle(artifacts)
    covered = bundle["covered_artifact_hashes"]
    assert covered["security_review_package_hash"] == "srhash"
    assert json.dumps(bundle)  # serializable
