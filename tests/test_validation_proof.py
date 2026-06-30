"""Tests for the validation proof package (Phase 19)."""

from __future__ import annotations

import zipfile
from dataclasses import replace
from pathlib import Path

from codetrials.appsec_twin.auth import infer_auth_model
from codetrials.appsec_twin.compose import compose_twin
from codetrials.appsec_twin.store import init_layout, save_latest
from codetrials.validation.campaign import generate_by_category
from codetrials.validation.proof import (
    build_validation_proof,
    bundle_proof,
    explain_validation_proof,
    load_validation_proof,
    validation_proof_to_json,
    verify_validation_proof,
)
from codetrials.validation.runner import run_campaign
from codetrials.validation.store import save_record

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "appsec"


def _repo_with_run(tmp_path: Path) -> tuple[Path, str]:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    init_layout(tmp_path)
    save_latest(tmp_path, "auth-model.json", infer_auth_model(_FIX / "fastapi-app").to_dict())
    compose_twin(tmp_path)
    campaign = generate_by_category("twin_x", "idor")
    save_record(tmp_path, "campaigns", campaign.campaign_id, campaign.to_dict())
    result = run_campaign(tmp_path, campaign)
    save_record(tmp_path, "runs", result.run_id, result.to_dict())
    return tmp_path, result.run_id


def test_proof_generated_and_verifies(tmp_path: Path) -> None:
    repo, run_id = _repo_with_run(tmp_path)
    proof = build_validation_proof(repo, run_id)
    assert verify_validation_proof(proof)
    assert proof.decision == "validated_exploitable"
    assert "IDOR_VALIDATED" in proof.validated_reason_codes


def test_tampered_decision_fails(tmp_path: Path) -> None:
    repo, run_id = _repo_with_run(tmp_path)
    proof = build_validation_proof(repo, run_id)
    assert not verify_validation_proof(replace(proof, decision="not_reproduced"))


def test_tampered_graph_fails(tmp_path: Path) -> None:
    repo, run_id = _repo_with_run(tmp_path)
    proof = build_validation_proof(repo, run_id)
    assert not verify_validation_proof(replace(proof, exploit_graph_hash="0" * 64))


def test_tampered_run_fails(tmp_path: Path) -> None:
    repo, run_id = _repo_with_run(tmp_path)
    proof = build_validation_proof(repo, run_id)
    assert not verify_validation_proof(replace(proof, run_result_hash="0" * 64))


def test_roundtrip(tmp_path: Path) -> None:
    repo, run_id = _repo_with_run(tmp_path)
    proof = build_validation_proof(repo, run_id)
    path = tmp_path / "proof.json"
    path.write_text(validation_proof_to_json(proof), encoding="utf-8")
    assert verify_validation_proof(load_validation_proof(path))


def test_bundle_and_explain(tmp_path: Path) -> None:
    repo, run_id = _repo_with_run(tmp_path)
    out = tmp_path / "bundle.zip"
    bundle_proof(repo, run_id, out)
    with zipfile.ZipFile(out) as zf:
        assert "validation-proof.json" in zf.namelist()
    proof = build_validation_proof(repo, run_id)
    assert "Validation proof" in explain_validation_proof(proof)


def test_proof_public_safe(tmp_path: Path) -> None:
    repo, run_id = _repo_with_run(tmp_path)
    proof = build_validation_proof(repo, run_id)
    assert "/users/" not in validation_proof_to_json(proof)
