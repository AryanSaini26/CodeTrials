# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 23: WorkGraph proof valid/tampered/missing + bundle."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from codetrials.workgraph.common import find_forbidden_keys
from codetrials.workgraph.pipeline import build_proof
from codetrials.workgraph.proof import (
    WorkGraphProofError,
    build_workgraph_proof,
    bundle_proof,
    explain_proof,
    verify_workgraph_proof,
    workgraph_proof_from_dict,
)
from tests.workgraph_fixtures import artifacts


def test_valid_proof_verifies_and_public_safe() -> None:
    proof = build_proof(artifacts("feature"))
    assert verify_workgraph_proof(proof) is True
    assert find_forbidden_keys(proof.to_dict()) == []
    assert proof.proof_id in explain_proof(proof)


def test_tampered_hash_fails() -> None:
    proof = build_proof(artifacts("feature"))
    tampered = replace(proof, workgraph_hash="0" * 64)
    assert verify_workgraph_proof(tampered) is False


def test_tampered_release_gate_fails() -> None:
    proof = build_proof(artifacts("payment"))
    tampered = replace(proof, release_gate_hash="0" * 64)
    assert verify_workgraph_proof(tampered) is False


def test_roundtrip_and_missing() -> None:
    proof = build_proof(artifacts("feature"))
    assert verify_workgraph_proof(workgraph_proof_from_dict(proof.to_dict())) is True
    with pytest.raises(WorkGraphProofError):
        build_workgraph_proof(workgraph={"a": 1}, require_workgraph=True)


def test_bundle(tmp_path: Path) -> None:
    proof = build_proof(artifacts("feature"))
    assert bundle_proof(proof, tmp_path / "p.zip").is_file()
