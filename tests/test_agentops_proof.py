# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Tests for the AgentOps proof package (Phase 16)."""

from __future__ import annotations

import json
import zipfile
from dataclasses import replace
from pathlib import Path

import pytest

from codetrials.agentops.proof import (
    ProofError,
    build_agentops_proof,
    bundle_proof,
    explain_proof,
    proof_from_dict,
    verify_agentops_proof,
)

_ROUTING = {"decision": "route_to_agent", "reason_codes": ["AGENT_HIGH_TRUST_FOR_TASK"]}
_MONITOR = {"decision": "monitor_pause", "reason_codes": ["EARLY_WARNING_CI_TOUCH"]}


def _proof(**kw):
    base = dict(
        task={"task_id": "cttask_x"}, classified_task={"task_id": "cttask_x"},
        benchmark={"count": 3}, trust_model={"trust_model_id": "cttrust_x"},
        routing_policy="version: '1.0'\n", routing_decision=_ROUTING,
        trace_features={"features_hash": "h"}, monitor_result=_MONITOR,
        intervention={"action": "pause"},
    )
    base.update(kw)
    return build_agentops_proof(**base)


def test_build_and_verify() -> None:
    proof = _proof()
    assert proof.proof_id.startswith("ctagentopspf_")
    assert proof.decision == "monitor_pause"
    assert verify_agentops_proof(proof) is True


def test_requires_routing_or_monitor() -> None:
    with pytest.raises(ProofError):
        build_agentops_proof(routing_decision=None, monitor_result=None)


def test_required_benchmark_and_trust_model() -> None:
    with pytest.raises(ProofError):
        build_agentops_proof(routing_decision=_ROUTING, benchmark=None, require_benchmark=True)
    with pytest.raises(ProofError):
        build_agentops_proof(routing_decision=_ROUTING, trust_model=None, require_trust_model=True)


def test_tampered_routing_decision_fails() -> None:
    proof = _proof()
    tampered = replace(proof, routing_decision_hash="deadbeef")
    assert verify_agentops_proof(tampered) is False


def test_tampered_monitor_result_fails() -> None:
    proof = _proof()
    tampered = replace(proof, monitor_result_hash="deadbeef")
    assert verify_agentops_proof(tampered) is False


def test_decision_from_routing_when_no_monitor() -> None:
    proof = _proof(monitor_result=None)
    assert proof.decision == "route_to_agent"
    assert verify_agentops_proof(proof) is True


def test_roundtrip_and_public_safe() -> None:
    proof = _proof()
    blob = json.dumps(proof.to_dict())
    restored = proof_from_dict(json.loads(blob))
    assert verify_agentops_proof(restored) is True
    for forbidden in ("/Users/", "prompt", "diff", "pr_body", "https://"):
        assert forbidden not in blob


def test_bundle(tmp_path: Path) -> None:
    proof = _proof()
    out = bundle_proof(proof, {"routing_decision": _ROUTING, "monitor_result": _MONITOR},
                       tmp_path / "bundle.zip")
    assert out.is_file()
    with zipfile.ZipFile(out) as archive:
        names = archive.namelist()
        assert "agentops-proof.json" in names
        assert "manifest.json" in names


def test_explain_readable() -> None:
    assert "AgentOps proof" in explain_proof(_proof())
