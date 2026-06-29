"""Tests for the remediation proof package (Phase 22)."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from codetrials.remediation.model import Finding, finding_from_dict
from codetrials.remediation.proof import (
    build_remediation_proof,
    bundle_proof,
    explain_remediation_proof,
    load_remediation_proof,
    remediation_proof_to_json,
    verify_proof_bundle,
    verify_remediation_proof,
)
from codetrials.remediation.workflows.engine import run_remediation
from codetrials.remediation.workflows.patches import safe_patch_for


def _finding() -> Finding:
    f = finding_from_dict({
        "finding_id": "ctfnd_proof1", "source": "codeql", "source_finding_id": "1",
        "category": "sqli", "severity": "high", "confidence": "high",
        "file_category": "source", "path_hash": "abc", "line_bucket": "1-50",
        "public_safe_summary": "sqli", "created_at": "t", "cwe": "CWE-89",
    })
    assert isinstance(f, Finding)
    return f


def _repo_with_remediation(tmp_path: Path) -> tuple[Path, str]:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    from codetrials.remediation.store import (
        init_layout,
        save_finding_artifact,
        save_record,
    )

    init_layout(tmp_path)
    finding = _finding()
    save_record(tmp_path, "findings", finding.finding_id, finding.to_dict())
    result = run_remediation(tmp_path, finding, patch_diff=safe_patch_for(finding))
    save_record(tmp_path, "verification", f"{finding.finding_id}-risk-delta",
                result.risk_delta.to_dict())
    save_finding_artifact(tmp_path, finding.finding_id, "attempt-latest.json",
                          result.attempt.to_dict())
    return tmp_path, finding.finding_id


def test_proof_generated_and_verifies(tmp_path: Path) -> None:
    repo, finding_id = _repo_with_remediation(tmp_path)
    proof = build_remediation_proof(repo, finding_id)
    assert verify_remediation_proof(proof)
    assert proof.decision == "verified_fix"
    assert proof.scanner_source == "codeql"


def test_tampered_decision_fails(tmp_path: Path) -> None:
    repo, finding_id = _repo_with_remediation(tmp_path)
    proof = build_remediation_proof(repo, finding_id)
    assert not verify_remediation_proof(replace(proof, decision="not_fixed"))


def test_tampered_linked_hash_fails(tmp_path: Path) -> None:
    repo, finding_id = _repo_with_remediation(tmp_path)
    proof = build_remediation_proof(repo, finding_id)
    assert not verify_remediation_proof(replace(proof, verification_report_hash="0" * 64))


def test_roundtrip(tmp_path: Path) -> None:
    repo, finding_id = _repo_with_remediation(tmp_path)
    proof = build_remediation_proof(repo, finding_id)
    path = tmp_path / "proof.json"
    path.write_text(remediation_proof_to_json(proof), encoding="utf-8")
    assert verify_remediation_proof(load_remediation_proof(path))


def test_bundle_verifies_offline(tmp_path: Path) -> None:
    repo, finding_id = _repo_with_remediation(tmp_path)
    out = tmp_path / "bundle.zip"
    bundle_proof(repo, finding_id, out)
    assert verify_proof_bundle(out)


def test_explain_and_public_safe(tmp_path: Path) -> None:
    repo, finding_id = _repo_with_remediation(tmp_path)
    proof = build_remediation_proof(repo, finding_id)
    text = explain_remediation_proof(proof)
    assert "Remediation proof" in text
    serialized = remediation_proof_to_json(proof)
    assert "SELECT" not in serialized
    assert "/home/" not in serialized
