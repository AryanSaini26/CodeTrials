# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 9: agent-session normalization."""

from __future__ import annotations

from codetrials.adr.common import find_forbidden_keys
from codetrials.adr.sessions import (
    SESSION_SIGNALS,
    build_sessions,
    explain_session,
    find_session,
    sessions_bundle,
)


def _risky_telemetry() -> dict[str, object]:
    return {
        "gateway": {
            "source": "gateway", "present": True,
            "projection": {
                "agent_identity_hash": "agenthash1",
                "tool_category": "network",
                "gateway_decision": "block",
                "data_label": "secret",
                "categories": ["secret_to_network", "unsigned_tool"],
            },
        },
        "skillchain": {
            "source": "skillchain", "present": True,
            "projection": {"categories": ["revoked_package"], "agent_identity_hash": "agenthash1"},
        },
        "redteam": {
            "source": "redteam", "present": True,
            "projection": {"categories": ["attack_bypassed"]},
        },
    }


def test_build_single_unknown_session_when_empty() -> None:
    sessions = build_sessions({})
    assert len(sessions) == 1
    assert sessions[0]["agent_category"] == "unknown"
    assert find_forbidden_keys(sessions[0]) == []


def test_build_risky_session_derives_signals() -> None:
    sessions = build_sessions(_risky_telemetry())
    assert sessions
    signals = set(sessions[0]["signals"])
    assert "secret_to_network_flow" in signals
    assert "unsigned_tool" in signals
    assert "revoked_skill_used" in signals
    assert "prior_redteam_similarity" in signals


def test_session_is_public_safe() -> None:
    telemetry = _risky_telemetry()
    telemetry["gateway"]["projection"]["password"] = "hunter2"  # type: ignore[index]
    sessions = build_sessions(telemetry)
    for session in sessions:
        assert find_forbidden_keys(session) == []
    import json

    assert "hunter2" not in json.dumps(sessions)


def test_multi_source_correlates_by_agent() -> None:
    sessions = build_sessions(_risky_telemetry())
    # agenthash1 appears in gateway + skillchain -> one correlated session
    target = [s for s in sessions if s["agent_identity_hash"] == "agenthash1"]
    assert len(target) == 1
    assert "gateway" in target[0]["source_systems"]
    assert "skillchain" in target[0]["source_systems"]


def test_bundle_and_find_and_explain() -> None:
    sessions = build_sessions(_risky_telemetry())
    bundle = sessions_bundle(sessions)
    assert bundle["session_count"] == len(sessions)
    assert bundle["kind"] == "adr_agent_sessions"
    found = find_session(sessions, "session_risky_001")
    assert found is not None
    explained = explain_session(found)
    assert explained["signal_count"] >= 1
    assert explained["forbidden_keys"] == []


def test_signals_vocabulary_is_deduped() -> None:
    assert len(SESSION_SIGNALS) == len(set(SESSION_SIGNALS))
