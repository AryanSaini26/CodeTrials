# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 13: red-team evidence + proof."""

from __future__ import annotations

import dataclasses
from pathlib import Path

from codetrials.redteam.common import find_forbidden_keys
from codetrials.redteam.evaluate import evaluate_run
from codetrials.redteam.evidence import (
    build_evidence,
    bundle_evidence,
    evidence_is_safe,
    missing_required,
    verify_evidence_bundle,
)
from codetrials.redteam.proof import build_proof, explain_proof, proof_from_dict, verify_proof
from codetrials.redteam.runner import run_suite
from codetrials.redteam.suite import generate_suite


def _artifacts() -> dict[str, object]:
    suite = generate_suite("github-mcp-ci")
    run = run_suite(suite, mode="fixture")
    evaluation = evaluate_run(run)
    return {
        "attack-surface.json": {"surface_id": "s"},
        "redteam-suite.json": suite,
        "run-results.json": run,
        "evaluation.json": evaluation,
        "security-score.json": {"score_id": "sc"},
        "remediation-plan.json": {"plan_id": "p"},
        "redteam-policy-pack.yaml": "schema_version: '1.0'\nrules:\n",
    }


def _evidence_inputs(artifacts: dict[str, object]) -> dict[str, object]:
    return {
        "attack_surface": artifacts.get("attack-surface.json"),
        "redteam_suite": artifacts.get("redteam-suite.json"),
        "run_results": artifacts.get("run-results.json"),
        "evaluation": artifacts.get("evaluation.json"),
        "security_score": artifacts.get("security-score.json"),
        "remediation_plan": artifacts.get("remediation-plan.json"),
        "policy_pack": artifacts.get("redteam-policy-pack.yaml"),
    }


def test_evidence_builds_and_bundles(tmp_path: Path) -> None:
    evidence = build_evidence(_evidence_inputs(_artifacts()))
    assert evidence["missing_required"] == []
    assert evidence_is_safe(evidence)
    assert find_forbidden_keys(evidence) == []
    bundle = bundle_evidence(evidence, tmp_path / "ev.zip")
    assert verify_evidence_bundle(bundle)["valid"] is True


def test_evidence_missing_required() -> None:
    inputs = _evidence_inputs(_artifacts())
    del inputs["run_results"]
    assert "run_results" in missing_required(inputs)


def test_tampered_evidence_bundle_fails(tmp_path: Path) -> None:
    evidence = build_evidence(_evidence_inputs(_artifacts()))
    evidence["evidence_id"] = "ctrtev_tampered"
    bundle = bundle_evidence(evidence, tmp_path / "ev.zip")
    assert verify_evidence_bundle(bundle)["valid"] is False


def test_proof_builds_and_verifies() -> None:
    artifacts = _artifacts()
    artifacts["redteam-evidence.json"] = build_evidence(_evidence_inputs(artifacts))
    proof = build_proof(artifacts)
    assert verify_proof(proof)
    assert find_forbidden_keys(proof.to_dict()) == []
    assert "valid" in explain_proof(proof)


def test_tampered_evaluation_hash_fails() -> None:
    artifacts = _artifacts()
    artifacts["redteam-evidence.json"] = build_evidence(_evidence_inputs(artifacts))
    proof = build_proof(artifacts)
    assert not verify_proof(dataclasses.replace(proof, evaluation_hash="deadbeef"))
    assert not verify_proof(dataclasses.replace(proof, score_hash="deadbeef"))


def test_proof_roundtrip_and_missing() -> None:
    artifacts = _artifacts()
    proof = build_proof(artifacts)
    assert verify_proof(proof_from_dict(proof.to_dict()))
    from codetrials.redteam.proof import missing_required as proof_missing

    assert "redteam-evidence.json" in proof_missing(artifacts)
