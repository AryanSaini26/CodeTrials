# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 17: enterprise proof."""

from __future__ import annotations

import dataclasses

from codetrials.enterprise.audit_log import build_from_artifacts, render_jsonl
from codetrials.enterprise.common import find_forbidden_keys
from codetrials.enterprise.proof import (
    build_proof,
    explain_proof,
    missing_required,
    proof_from_dict,
    verify_proof,
)


def _artifacts() -> dict[str, object]:
    evaluation = {"evaluation_id": "ctenteval_x", "worst_decision": "gateway_dataflow_blocked",
                  "reason_codes": ["GATEWAY_SECRET_TO_NETWORK_BLOCKED"]}
    inventory = {"inventory_id": "ctentinv_x"}
    audit = render_jsonl(build_from_artifacts(
        {"enterprise-inventory.json": inventory, "evaluation.json": evaluation}))
    return {
        "enterprise-config.yaml": "version: '1.0'\n",
        "enterprise-inventory.json": inventory,
        "enterprise-policy.yaml": "profile: github-mcp-ci\n",
        "evaluation.json": evaluation,
        "audit-log.jsonl": audit,
    }


def test_proof_builds_and_verifies() -> None:
    proof = build_proof(_artifacts())
    assert verify_proof(proof)
    assert proof.decision == "gateway_dataflow_blocked"
    assert find_forbidden_keys(proof.to_dict()) == []


def test_tampered_evaluation_hash_fails() -> None:
    proof = build_proof(_artifacts())
    tampered = dataclasses.replace(proof, evaluation_hash="deadbeef")
    assert not verify_proof(tampered)


def test_tampered_audit_head_fails() -> None:
    proof = build_proof(_artifacts())
    tampered = dataclasses.replace(proof, audit_head_hash="0" * 64)
    assert not verify_proof(tampered)


def test_missing_required_detected() -> None:
    artifacts = _artifacts()
    del artifacts["audit-log.jsonl"]
    assert "audit-log.jsonl" in missing_required(artifacts)


def test_roundtrip_and_explain() -> None:
    proof = build_proof(_artifacts())
    restored = proof_from_dict(proof.to_dict())
    assert verify_proof(restored)
    assert "valid" in explain_proof(proof)


def test_unsigned_proof_invalid() -> None:
    proof = build_proof(_artifacts())
    unsigned = dataclasses.replace(proof, signature="")
    assert not verify_proof(unsigned)
