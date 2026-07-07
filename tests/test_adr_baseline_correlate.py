# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 18-19: behavioral baselines and correlation graph."""

from __future__ import annotations

from codetrials.adr.baseline import build_baseline, compare_baseline, explain_baseline
from codetrials.adr.common import find_forbidden_keys
from codetrials.adr.correlate import correlate, explain_graph
from codetrials.adr.engine import run_detections
from codetrials.adr.packs import build_pack
from codetrials.adr.sessions import build_sessions


def _session(sid: str, agent: str, *, tools: list[str], signals: list[str]) -> dict[str, object]:
    return {
        "session_id": sid,
        "agent_identity_hash": agent,
        "agent_category": "coding",
        "tool_categories": tools,
        "data_labels": [],
        "credential_scope_categories": [],
        "gateway_decisions": [],
        "policy_decisions": [],
        "task_category": "backend_api",
        "risk_domain": "standard",
        "time_window_bucket": "short",
        "public_safe_summary": f"{sid}: test",
        "signals": signals,
    }


# --- baselines --------------------------------------------------------------

def test_baseline_stable_no_drift() -> None:
    sessions = [_session("s1", "a1", tools=["fs"], signals=[])]
    baseline = build_baseline(sessions)
    drift = compare_baseline(sessions, baseline)
    assert not drift["has_drift"]
    assert drift["new_bucket_count"] == 0


def test_baseline_flags_new_tool() -> None:
    baseline = build_baseline([_session("s1", "a1", tools=["fs"], signals=[])])
    drift = compare_baseline([_session("s2", "a1", tools=["network"], signals=[])], baseline)
    assert drift["has_drift"]
    assert "network" in drift["drift_dimensions"]["tool_categories"]


def test_baseline_flags_new_agent_category() -> None:
    baseline = build_baseline([_session("s1", "a1", tools=["fs"], signals=[])])
    new = _session("s2", "a2", tools=["fs"], signals=[])
    new["agent_category"] = "security"
    drift = compare_baseline([new], baseline)
    assert "agent_category" in drift["drift_dimensions"]


def test_baseline_explain_and_privacy() -> None:
    baseline = build_baseline([_session("s1", "a1", tools=["fs"], signals=[])])
    info = explain_baseline(baseline)
    assert info["session_count"] == 1
    assert find_forbidden_keys(baseline) == []


# --- correlation ------------------------------------------------------------

def _results(sessions: list[dict[str, object]]) -> dict[str, object]:
    return run_detections(sessions, build_pack("strict-security"))


def test_single_signal_low_confidence() -> None:
    sessions = [_session("s1", "a1", tools=["network"], signals=["secret_to_network_flow"])]
    graph = correlate(_results(sessions), sessions)
    assert graph["node_count"] == 1
    assert graph["cluster_count"] == 1
    assert graph["clusters"][0]["confidence"] == "low"


def test_multi_signal_same_session_high_confidence() -> None:
    sessions = [_session(
        "s1", "a1", tools=["network"],
        signals=["secret_to_network_flow", "unsigned_tool", "revoked_skill_used"])]
    graph = correlate(_results(sessions), sessions)
    assert graph["node_count"] == 3
    cluster = graph["clusters"][0]
    assert cluster["node_count"] == 3
    assert "same_session" in cluster["link_types"]
    assert cluster["confidence"] in ("medium", "high")


def test_separate_sessions_no_cross_edge() -> None:
    sessions = [
        _session("s1", "a1", tools=["fs"], signals=["unsigned_tool"]),
        _session("s2", "a2", tools=["fs"], signals=["revoked_skill_used"]),
    ]
    graph = correlate(_results(sessions), sessions)
    # two distinct categories in distinct sessions/agents -> no edges
    assert graph["edge_count"] == 0
    assert graph["cluster_count"] == 2


def test_same_category_across_sessions_links() -> None:
    sessions = [
        _session("s1", "a1", tools=["fs"], signals=["unsigned_tool"]),
        _session("s2", "a2", tools=["fs"], signals=["unsigned_tool"]),
    ]
    graph = correlate(_results(sessions), sessions)
    assert graph["edge_count"] >= 1
    links = {e["link_type"] for e in graph["edges"]}
    assert "same_incident_fingerprint" in links


def test_graph_explain_and_privacy() -> None:
    sessions = build_sessions({
        "gateway": {"source": "gateway", "present": True, "projection": {
            "agent_identity_hash": "a1", "categories": ["secret_to_network", "unsigned_tool"]}},
    })
    graph = correlate(_results(sessions), sessions)
    info = explain_graph(graph)
    assert info["node_count"] == graph["node_count"]
    assert find_forbidden_keys(graph) == []
