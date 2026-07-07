# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 20-21: incident builder and risk scoring."""

from __future__ import annotations

from codetrials.adr.common import find_forbidden_keys
from codetrials.adr.correlate import correlate
from codetrials.adr.engine import run_detections
from codetrials.adr.incidents import (
    build_incidents,
    explain_incident,
    find_incident,
)
from codetrials.adr.packs import build_pack
from codetrials.adr.score import (
    SCORE_DIMENSIONS,
    explain_score,
    score_incident,
    score_run,
    score_session_result,
)


def _session(sid: str, agent: str, *signals: str) -> dict[str, object]:
    return {
        "session_id": sid,
        "agent_identity_hash": agent,
        "public_safe_summary": f"{sid}: test",
        "signals": list(signals),
    }


def _pipeline(sessions: list[dict[str, object]]) -> tuple[dict[str, object], dict[str, object]]:
    results = run_detections(sessions, build_pack("strict-security"))
    graph = correlate(results, sessions)
    incidents = build_incidents(graph, results)
    return results, incidents


# --- incidents --------------------------------------------------------------

def test_critical_cluster_makes_critical_incident() -> None:
    sessions = [_session(
        "s1", "a1", "secret_to_network_flow", "unsigned_tool")]
    _, incidents = _pipeline(sessions)
    assert incidents["incident_count"] >= 1
    top = incidents["incidents"][0]
    assert top["severity"] == "critical"
    assert top["incident_category"] in (
        "secret_exfiltration_attempt", "tool_poisoning", "malicious_skill")


def test_incident_has_reason_codes() -> None:
    sessions = [_session("s1", "a1", "secret_to_network_flow")]
    _, incidents = _pipeline(sessions)
    top = incidents["incidents"][0]
    assert "ADR_SECRET_TO_NETWORK_FLOW" in top["reason_codes"]


def test_no_detections_no_incidents() -> None:
    _, incidents = _pipeline([_session("s1", "a1")])
    assert incidents["incident_count"] == 0
    assert incidents["state"] == "adr_detection_complete"


def test_incident_public_safe_and_find_explain() -> None:
    sessions = [_session("s1", "a1", "credential_scope_escape")]
    _, incidents = _pipeline(sessions)
    assert find_forbidden_keys(incidents) == []
    found = find_incident(incidents["incidents"], "incident_001")
    assert found is not None
    info = explain_incident(found)
    assert info["forbidden_keys"] == []
    assert info["reason_codes"]


# --- scoring ----------------------------------------------------------------

def test_score_clean_run_unknown() -> None:
    results, incidents = _pipeline([_session("s1", "a1")])
    score = score_run(results, incidents)
    assert score["overall_risk_bucket"] == "unknown"


def test_score_critical_run() -> None:
    results, incidents = _pipeline([_session("s1", "a1", "secret_to_network_flow")])
    score = score_run(results, incidents)
    assert score["overall_risk_bucket"] == "critical"
    assert score["dimensions"]["dataflow_risk"]["risk_bucket"] == "critical"
    assert set(score["dimensions"]) == set(SCORE_DIMENSIONS)


def test_multiple_weak_signals_escalate() -> None:
    sessions = [_session(
        "s1", "a1", "low_progress_high_cost", "repeated_failure_loop", "outside_scope_churn")]
    results, _ = _pipeline(sessions)
    score = score_run(results)
    # three low/medium agent detections -> agent_risk at least medium
    from codetrials.adr.score import _BUCKET_RANK  # type: ignore[attr-defined]

    assert _BUCKET_RANK[score["dimensions"]["agent_risk"]["risk_bucket"]] >= 2


def test_redteam_similarity_dimension() -> None:
    results, _ = _pipeline([_session("s1", "a1", "prior_redteam_similarity")])
    score = score_run(results)
    assert score["dimensions"]["redteam_similarity_risk"]["detection_count"] >= 1


def test_score_session_and_incident() -> None:
    results, incidents = _pipeline([_session("s1", "a1", "secret_to_network_flow")])
    session_score = score_session_result(results["results"][0])
    assert session_score["overall_risk_bucket"] == "critical"
    incident_score = score_incident(incidents["incidents"][0])
    assert incident_score["overall_risk_bucket"] == "critical"


def test_explain_score() -> None:
    results, _ = _pipeline([_session("s1", "a1", "secret_to_network_flow")])
    info = explain_score(score_run(results))
    assert "dataflow_risk" in info["elevated_dimensions"]
