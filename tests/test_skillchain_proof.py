# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Skillchain proof package."""

from __future__ import annotations

from dataclasses import replace

from codetrials.skillchain.common import find_forbidden_keys
from codetrials.skillchain.pipeline import build_proof, run_pipeline
from codetrials.skillchain.proof import skillchain_proof_from_dict, verify_skillchain_proof
from tests.skillchain_fixtures import playbook_package


def test_proof_verifies() -> None:
    package = playbook_package()
    proof = build_proof(package, run_pipeline(package))
    assert verify_skillchain_proof(proof)
    assert skillchain_proof_from_dict(proof.to_dict()).proof_id == proof.proof_id
    assert find_forbidden_keys(proof.to_dict()) == []


def test_tampered_proof_fails() -> None:
    package = playbook_package()
    proof = build_proof(package, run_pipeline(package))
    assert not verify_skillchain_proof(replace(proof, manifest_hash="deadbeef"))
