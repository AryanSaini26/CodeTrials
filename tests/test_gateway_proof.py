# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 21: gateway proof."""

from __future__ import annotations

from dataclasses import replace

from codetrials.gateway.common import find_forbidden_keys
from codetrials.gateway.demo_fixture import build_demo_fixture
from codetrials.gateway.pipeline import build_proof
from codetrials.gateway.proof import gateway_proof_from_dict, verify_gateway_proof


def test_proof_verifies() -> None:
    proof = build_proof(build_demo_fixture("blocked-secret-exfiltration").artifacts)
    assert verify_gateway_proof(proof)
    assert gateway_proof_from_dict(proof.to_dict()).proof_id == proof.proof_id
    assert find_forbidden_keys(proof.to_dict()) == []


def test_tampered_proof_fails() -> None:
    proof = build_proof(build_demo_fixture("blocked-secret-exfiltration").artifacts)
    assert not verify_gateway_proof(replace(proof, policy_hash="deadbeef"))
