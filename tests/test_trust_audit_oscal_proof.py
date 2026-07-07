# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 20-22: audit package, OSCAL-style export, and trust proof."""

from __future__ import annotations

import dataclasses
from pathlib import Path

from codetrials.trust.audit_package import audit_package_files, generate_audit_package
from codetrials.trust.common import find_forbidden_keys
from codetrials.trust.control_eval import evaluate_controls
from codetrials.trust.oscal import control_results, export_oscal, validate_oscal
from codetrials.trust.proof import build_proof, proof_from_dict, verify_proof


def _entry(source: str) -> dict[str, object]:
    return {"source_system": source, "evidence_category": "proof", "proof_status": "valid",
            "freshness_bucket": "fresh", "artifact_hash": f"h_{source}",
            "evidence_id": f"e_{source}"}


def _eval() -> dict[str, object]:
    sources = ("gateway", "enterprise", "redteam", "adr", "skillchain", "workgraph")
    return evaluate_controls({"entries": [_entry(s) for s in sources]})


def _artifacts() -> dict[str, object]:
    ev = _eval()
    return {
        "evidence-index.json": {"evidence_count": 6, "entries": []},
        "governance-inventory.json": {"present_count": 12},
        "control-evaluation.json": ev,
        "framework-map.json": {"framework_id": "iso-42001", "state": "trust_framework_gap"},
        "trust-score.json": {"overall_bucket": "medium", "state": "trust_score_medium"},
        "gap-analysis.json": {"gap_count": 1},
    }


# --- OSCAL ------------------------------------------------------------------

def test_oscal_export_and_validate() -> None:
    export = export_oscal(_eval(), {"framework_id": "iso-42001"})
    assert export["kind"] == "trust_oscal_style_export"
    assert "not a certification" in export["note"].lower()
    ok, errors = validate_oscal(export)
    assert ok, errors
    assert find_forbidden_keys(export) == []


def test_oscal_rejects_bad() -> None:
    ok, errors = validate_oscal({"kind": "wrong", "findings": [{"finding_status": "bogus"}]})
    assert not ok
    assert errors


def test_control_results_export() -> None:
    results = control_results(_eval())
    assert results["count"] == len(_eval()["results"])


# --- proof ------------------------------------------------------------------

def test_proof_valid_and_roundtrip() -> None:
    proof = build_proof(_artifacts())
    assert verify_proof(proof)
    assert verify_proof(proof_from_dict(proof.to_dict()))
    assert proof.trust_state == "trust_score_medium"


def test_proof_tampered_evidence_index_fails() -> None:
    proof = build_proof(_artifacts())
    tampered = dataclasses.replace(proof, evidence_index_hash="deadbeef")
    assert not verify_proof(tampered)


def test_proof_tampered_framework_map_fails() -> None:
    proof = build_proof(_artifacts())
    tampered = dataclasses.replace(proof, framework_map_hash="deadbeef")
    assert not verify_proof(tampered)


def test_proof_tampered_questionnaire_fails() -> None:
    artifacts = dict(_artifacts())
    artifacts["questionnaire-answers.md"] = "# answers\n"
    proof = build_proof(artifacts)
    tampered = dataclasses.replace(proof, questionnaire_answers_hash="deadbeef")
    assert not verify_proof(tampered)


def test_proof_privacy() -> None:
    proof = build_proof(_artifacts())
    assert find_forbidden_keys(proof.to_dict()) == []


# --- audit package ----------------------------------------------------------

def test_audit_package_generates(tmp_path: Path) -> None:
    artifacts = dict(_artifacts())
    proof = build_proof(artifacts)
    artifacts["trust-proof.json"] = proof.to_dict()
    out = generate_audit_package(artifacts, tmp_path / "audit")
    for name in audit_package_files():
        assert (out / name).is_file(), name


def test_audit_package_states_limitations(tmp_path: Path) -> None:
    out = generate_audit_package(_artifacts(), tmp_path / "audit")
    readme = (out / "README.md").read_text(encoding="utf-8").lower()
    assert "not" in readme and "certification" in readme
    limitations = (out / "limitations.md").read_text(encoding="utf-8").lower()
    assert "not an audit" in limitations


def test_audit_package_proof_verification(tmp_path: Path) -> None:
    artifacts = dict(_artifacts())
    proof = build_proof(artifacts)
    artifacts["trust-proof.json"] = proof.to_dict()
    out = generate_audit_package(artifacts, tmp_path / "audit")
    verification = (out / "proof-verification.md").read_text(encoding="utf-8")
    assert "valid" in verification.lower()
