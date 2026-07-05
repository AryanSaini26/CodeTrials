# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 20: evidence bundle."""

from __future__ import annotations

from pathlib import Path

from codetrials.gateway.common import find_forbidden_keys
from codetrials.gateway.demo_fixture import build_demo_fixture
from codetrials.gateway.evidence import build_evidence, bundle_evidence, verify_evidence_bundle


def _artifacts() -> dict[str, object | None]:
    a = build_demo_fixture("blocked-secret-exfiltration").artifacts
    return {"agent": a.agent, "tool": a.tool, "policy": a.policy,
            "call_decision": a.call_decision, "dataflow": a.dataflow}


def test_evidence_verifies(tmp_path: Path) -> None:
    artifacts = _artifacts()
    evidence = build_evidence(artifacts)
    assert find_forbidden_keys(evidence.to_dict()) == []
    bundle = bundle_evidence(evidence, artifacts, tmp_path / "ev.zip")
    assert verify_evidence_bundle(bundle)["verified"]


def test_tampered_evidence_fails(tmp_path: Path) -> None:
    artifacts = _artifacts()
    evidence = build_evidence(artifacts)
    bundle = bundle_evidence(evidence, {**artifacts, "policy": {"tampered": True}},
                             tmp_path / "ev.zip")
    assert not verify_evidence_bundle(bundle)["verified"]
