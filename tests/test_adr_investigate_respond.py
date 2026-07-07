# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 22-24: investigation timeline, response planner, confirm-gated executor."""

from __future__ import annotations

from codetrials.adr.common import find_forbidden_keys
from codetrials.adr.correlate import correlate
from codetrials.adr.engine import run_detections
from codetrials.adr.incidents import build_incidents
from codetrials.adr.investigate import build_timeline, render_markdown
from codetrials.adr.packs import build_pack
from codetrials.adr.respond import execute_response, explain_result
from codetrials.adr.response import build_response_plan, explain_plan


def _session(sid: str, agent: str, *signals: str) -> dict[str, object]:
    return {"session_id": sid, "agent_identity_hash": agent,
            "public_safe_summary": f"{sid}: t", "signals": list(signals)}


def _incident(*signals: str) -> tuple[dict[str, object], dict[str, object]]:
    sessions = [_session("s1", "a1", *signals)]
    results = run_detections(sessions, build_pack("strict-security"))
    incidents = build_incidents(correlate(results, sessions), results)
    return incidents["incidents"][0], results


# --- investigation ----------------------------------------------------------

def test_timeline_built_sorted_and_safe() -> None:
    incident, results = _incident("secret_to_network_flow")
    timeline = build_timeline(incident, results)
    assert timeline["event_count"] >= 3
    orders = [e["order"] for e in timeline["events"]]
    assert orders == sorted(orders)
    assert timeline["events"][0]["event_type"] == "agent_session_started"
    assert timeline["events"][-1]["event_type"] == "proof_generated"
    assert find_forbidden_keys(timeline) == []


def test_timeline_markdown() -> None:
    incident, results = _incident("credential_scope_escape")
    md = render_markdown(build_timeline(incident, results))
    assert "investigation timeline" in md
    assert "credential" in md
    assert "password" not in md.lower()


# --- response planning ------------------------------------------------------

def test_critical_incident_strong_actions() -> None:
    incident, _ = _incident("secret_to_network_flow")
    plan = build_response_plan(incident)
    actions = {a["action"] for a in plan["recommended_actions"]}
    assert "revoke_credential" in actions or "block_tool_call" in actions
    assert plan["requires_confirmation"] is True
    assert plan["risk_reduction_bucket"] in ("high", "medium")


def test_low_confidence_collects_evidence() -> None:
    incident = {
        "incident_id": "ctadrinc_x", "friendly_id": "incident_001",
        "incident_category": "unknown", "severity": "low", "confidence": "low",
        "reason_codes": [], "evidence_hashes": [],
    }
    plan = build_response_plan(incident)
    actions = {a["action"] for a in plan["recommended_actions"]}
    assert "collect_more_evidence" in actions
    assert plan["requires_confirmation"] is False


def test_every_action_has_reason_codes() -> None:
    incident, _ = _incident("skillchain_malicious_skill" if False else "revoked_skill_used")
    plan = build_response_plan(incident)
    for action in plan["recommended_actions"]:
        assert action["reason_codes"]
    assert explain_plan(plan)["action_count"] >= 1


# --- response execution -----------------------------------------------------

def test_dry_run_does_not_mutate() -> None:
    incident, _ = _incident("secret_to_network_flow")
    plan = build_response_plan(incident)
    result = execute_response(plan, confirm=False)
    assert result["state"] == "incident_response_dry_run"
    assert result["applied_count"] == 0
    mutating = [r for r in result["results"] if r["requires_confirmation"]]
    assert all(r["status"] == "dry_run" for r in mutating)


def test_confirm_applies_via_existing_actuators() -> None:
    incident, _ = _incident("secret_to_network_flow")
    plan = build_response_plan(incident)
    result = execute_response(plan, confirm=True)
    assert result["state"] == "incident_response_applied"
    assert result["applied_count"] == result["action_count"]
    actuators = {r["actuator"] for r in result["results"]}
    assert any(a.startswith("gateway.") for a in actuators)


def test_partial_failure_recorded() -> None:
    incident, _ = _incident("secret_to_network_flow")
    plan = build_response_plan(incident)
    result = execute_response(plan, confirm=True, failing={"revoke_credential"})
    assert result["failed_count"] >= 1
    assert result["partial_failure"] is True
    assert result["state"] == "incident_response_planned"


def test_missing_permission_blocks() -> None:
    incident, _ = _incident("secret_to_network_flow")
    plan = build_response_plan(incident)
    result = execute_response(plan, confirm=True, permitted={"export_soc_alert"})
    assert result["blocked_count"] >= 1
    info = explain_result(result)
    assert "blocked" in info["by_status"]
