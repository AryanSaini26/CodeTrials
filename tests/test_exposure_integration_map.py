# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 1: v3.7 integration map + Agentic Exposure foundation."""

from __future__ import annotations

from pathlib import Path

from codetrials.exposure import reasons
from codetrials.exposure.common import (
    find_forbidden_keys,
    hash_obj,
    sign_canonical,
    verify_signature,
)

_REPO = Path(__file__).resolve().parents[1]


def test_integration_map_states_complement_not_replace() -> None:
    doc = _REPO / "docs/engineering/v3.7-agentic-exposure-integration-map.md"
    assert doc.is_file()
    text = " ".join(doc.read_text(encoding="utf-8").lower().split())
    assert "not a greenfield build" in text
    assert "does not replace" in text
    assert "does not rebuild" in text or "must not rebuild" in text
    assert "source-free" in text
    for system in ("agent identity fabric", "mcp trust fabric", "change assurance", "gateway"):
        assert system in text, system
    for step in ("exposure graph", "blast radius", "choke point", "signed proofs"):
        assert step in text, step


def test_reason_codes_and_states() -> None:
    assert len(reasons.EXPOSURE_REASON_CODES) == 20
    assert reasons.is_reason("EXPOSURE_PROOF_INVALID")
    proof_invalid = reasons.reason("EXPOSURE_PROOF_INVALID")
    assert proof_invalid is not None and proof_invalid.severity == "critical"
    assert set(reasons.EXPOSURE_STATES) >= {
        "exposure_low", "exposure_critical", "exposure_blocked_by_control",
        "exposure_requires_remediation", "exposure_proof_valid", "exposure_proof_invalid"}
    assert reasons.state_for_reason("EXPOSURE_BLAST_RADIUS_CRITICAL") == "exposure_critical"


def test_vocabularies_are_complete() -> None:
    assert len(reasons.NODE_CATEGORIES) == 14
    assert len(reasons.EDGE_CATEGORIES) == 13
    assert len(reasons.BLAST_RADIUS_SCENARIOS) == 10
    assert len(reasons.CHOKEPOINT_CATEGORIES) == 12
    assert len(reasons.REMEDIATION_CATEGORIES) == 13
    assert len(reasons.SCORECARD_DIMENSIONS) == 11
    assert "mcp-trust" in reasons.FEED_TARGETS
    assert "identity" in reasons.FEED_TARGETS


def test_bucket_helpers() -> None:
    assert reasons.worst_bucket(("low", "critical", "medium")) == "critical"
    assert reasons.worst_bucket(("unknown", "none"), default="low") == "low"
    assert reasons.state_for_blast_radius("critical") == "exposure_critical"
    assert reasons.state_for_blast_radius("none") == "exposure_low"
    assert reasons.risk_rank("critical") > reasons.risk_rank("high")


def test_signing_boundary_shared() -> None:
    payload = {"exposure_graph_hash": "abc", "blast_radius_bucket": "high"}
    sig = sign_canonical(payload)
    assert verify_signature(payload, sig)
    assert not verify_signature({"exposure_graph_hash": "x"}, sig)
    assert find_forbidden_keys({"node_category": "agent_identity", "risk_bucket": "high"}) == []
    assert hash_obj(payload)
