# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 20: rollout proof valid/tampered/missing + bundle."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from codetrials.rollout.evidence import find_forbidden_keys
from codetrials.rollout.pipeline import build_proof, run_pipeline
from codetrials.rollout.proof import (
    RolloutProofError,
    build_rollout_proof,
    bundle_rollout_proof,
    explain_rollout_proof,
    rollout_proof_from_dict,
    verify_rollout_proof,
)
from tests.rollout_fixtures import org_evidence


def _artifacts():
    return run_pipeline(org_evidence())


def test_valid_proof_verifies_and_is_public_safe() -> None:
    proof = build_proof(_artifacts())
    assert verify_rollout_proof(proof) is True
    assert find_forbidden_keys(proof.to_dict()) == []
    assert proof.proof_id in explain_rollout_proof(proof)


def test_tampered_hash_fails() -> None:
    proof = build_proof(_artifacts())
    tampered = replace(proof, risk_analysis_hash="0" * 64)
    assert verify_rollout_proof(tampered) is False


def test_roundtrip_preserves_validity() -> None:
    proof = build_proof(_artifacts())
    assert verify_rollout_proof(rollout_proof_from_dict(proof.to_dict())) is True


def test_missing_evidence_raises() -> None:
    with pytest.raises(RolloutProofError):
        build_rollout_proof(portfolio={"recommendations": []}, require_evidence=True)


def test_bundle(tmp_path: Path) -> None:
    artifacts = _artifacts()
    proof = build_proof(artifacts)
    out = bundle_rollout_proof(proof, artifacts.as_map(), tmp_path / "b.zip")
    assert out.is_file()
