# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 1: v3.8 integration map + Control Tower foundation."""

from __future__ import annotations

from pathlib import Path

from codetrials.control_tower import reasons
from codetrials.control_tower.common import (
    find_forbidden_keys,
    hash_obj,
    sign_canonical,
    verify_signature,
)

_REPO = Path(__file__).resolve().parents[1]


def test_integration_map_states_complement_not_replace() -> None:
    doc = _REPO / "docs/engineering/v3.8-control-tower-integration-map.md"
    assert doc.is_file()
    text = " ".join(doc.read_text(encoding="utf-8").lower().split())
    assert "not a greenfield build" in text
    assert "does not replace" in text
    assert "does not rebuild" in text or "must not rebuild" in text
    assert "source-free" in text
    assert "siem/soar" in text or "siem" in text
    for system in ("agentic exposure", "agent identity", "mcp trust", "gateway"):
        assert system in text, system
    for step in ("snapshot", "drift", "control", "signed"):
        assert step in text, step


def test_reason_codes_and_states() -> None:
    assert len(reasons.CONTROL_TOWER_REASON_CODES) == 23
    assert reasons.is_reason("CONTROL_TOWER_PROOF_INVALID")
    proof_invalid = reasons.reason("CONTROL_TOWER_PROOF_INVALID")
    assert proof_invalid is not None and proof_invalid.severity == "critical"
    assert set(reasons.CONTROL_TOWER_STATES) >= {
        "control_tower_healthy", "control_tower_critical", "control_tower_action_required",
        "control_tower_proof_valid", "control_tower_proof_invalid"}
    assert reasons.state_for_reason("CONTROL_TOWER_DRIFT_CRITICAL") == "control_tower_critical"


def test_vocabularies_are_complete() -> None:
    assert len(reasons.SNAPSHOT_SOURCES) == 13
    assert len(reasons.DRIFT_CATEGORIES) == 17
    assert len(reasons.CONTROL_CATEGORIES) == 15
    assert len(reasons.POLICY_SLOS) == 10
    assert len(reasons.TREND_CATEGORIES) == 10
    assert len(reasons.MOBILIZATION_ACTIONS) == 13
    assert len(reasons.EXPORT_PROFILES) == 9
    assert set(reasons.FEED_TARGETS) == {"trust", "exposure", "adr", "live", "launch"}


def test_bucket_helpers() -> None:
    assert reasons.worst_bucket(("low", "critical", "medium")) == "critical"
    assert reasons.worst_bucket(("unknown", "none"), default="low") == "low"
    assert reasons.state_for_severity("critical") == "control_tower_critical"
    assert reasons.state_for_severity("none") == "control_tower_healthy"
    assert reasons.risk_rank("critical") > reasons.risk_rank("high")


def test_signing_boundary_shared() -> None:
    payload = {"snapshot_hash": "abc", "drift_severity_bucket": "high"}
    sig = sign_canonical(payload)
    assert verify_signature(payload, sig)
    assert not verify_signature({"snapshot_hash": "x"}, sig)
    assert find_forbidden_keys(
        {"control_category": "proof_before_merge", "risk_bucket": "high"}) == []
    assert hash_obj(payload)
