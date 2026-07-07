# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 30-33: GitHub artifacts, schedule, intelligence link, metrics."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.adr.common import find_forbidden_keys
from codetrials.adr.export import build_alert
from codetrials.adr.github_artifacts import (
    COMMENT_MARKER,
    render_check_run,
    render_issue_comment,
    render_pr_comment,
)
from codetrials.adr.intelligence_link import (
    adr_contribution_buckets,
    adr_policy_pack,
    build_adr_advisories,
    contribution_is_aggregate_only,
)
from codetrials.adr.metrics import build_metrics, render_metrics_html
from codetrials.adr.schedule import (
    CADENCES,
    build_schedule,
    github_actions_workflow,
    is_valid_schedule,
    next_run_plan,
    validate_schedule,
)
from codetrials.adr.store import init_layout, save_latest


def _alert(risk: str, category: str = "secret_exfiltration_attempt") -> dict[str, object]:
    return build_alert(
        {"incidents": [{"friendly_id": "incident_001", "incident_category": category,
                        "severity": "critical", "confidence": "high", "reason_codes": []}]},
        {"overall_risk_bucket": risk}, None)


# --- github artifacts -------------------------------------------------------

def test_pr_comment_states() -> None:
    text = render_pr_comment(_alert("critical"))
    assert COMMENT_MARKER in text
    assert "CRITICAL" in text
    text_pass = render_pr_comment(_alert("low"))
    assert "PASS" in text_pass
    assert find_forbidden_keys({"c": text}) == []


def test_issue_comment_and_check() -> None:
    assert COMMENT_MARKER in render_issue_comment(_alert("high"))
    check = render_check_run(_alert("critical"))
    assert check["conclusion"] == "failure"
    assert check["state"] == "critical"
    check_ok = render_check_run(_alert("low"))
    assert check_ok["conclusion"] == "success"


# --- schedule ---------------------------------------------------------------

def test_all_cadences_build_and_validate() -> None:
    for cadence in CADENCES:
        schedule = build_schedule("detection-pack.yaml", cadence)
        assert is_valid_schedule(schedule)
        assert schedule["cadence"] == cadence


def test_invalid_cadence_rejected() -> None:
    ok, errors = validate_schedule({"kind": "adr_schedule", "cadence": "minutely"})
    assert not ok
    assert errors


def test_next_run_and_workflow() -> None:
    schedule = build_schedule("detection-pack.yaml", "hourly")
    plan = next_run_plan(schedule)
    assert "adr detect" in plan["steps"]
    workflow = github_actions_workflow(schedule)
    assert "codetrials-adr" in workflow
    assert "cron" in workflow


# --- intelligence -----------------------------------------------------------

def test_contribution_is_aggregate_only() -> None:
    detection_results = {
        "overall_session_state": "session_critical",
        "results": [{"detections": [
            {"detection_category": "secret_to_network_flow"}]}]}
    incidents = {"incidents": [{"incident_category": "secret_exfiltration_attempt"}]}
    contribution = adr_contribution_buckets(detection_results, incidents,
                                            {"overall_risk_bucket": "critical"})
    assert contribution_is_aggregate_only(contribution)
    assert find_forbidden_keys(contribution) == []


def test_advisories_and_pack() -> None:
    contribution = adr_contribution_buckets(
        {}, {"incidents": [{"incident_category": "tool_poisoning"}]}, {})
    advisories = build_adr_advisories(contribution)
    assert advisories
    pack = adr_policy_pack(contribution, "adr-policy-2026-07")
    assert pack["advisory_count"] == len(advisories)
    assert pack["aggregate_only"] is True


def test_contribution_excludes_forbidden() -> None:
    detection_results = {
        "results": [{"detections": [
            {"detection_category": "secret_to_network_flow", "password": "hunter2"}]}]}
    contribution = adr_contribution_buckets(detection_results, {}, {})
    assert "hunter2" not in json.dumps(contribution)


# --- metrics ----------------------------------------------------------------

def test_metrics_local_demo_labeled(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_latest(tmp_path, "telemetry-manifest.json", {"sources_present": 3})
    save_latest(tmp_path, "agent-sessions.json", {"session_count": 2})
    metrics = build_metrics(tmp_path)
    assert metrics["mode"] == "local_demo"
    assert metrics["telemetry_sources_ingested"] == 3
    assert metrics["sessions_built"] == 2
    html = render_metrics_html(metrics)
    assert "local demo" in html.lower()
    assert "revenue" not in html.lower()


def test_metrics_counts_responses(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_latest(tmp_path, "response-result.json", {
        "state": "incident_response_applied",
        "results": [{"action": "revoke_credential", "status": "applied"}]})
    metrics = build_metrics(tmp_path)
    assert metrics["responses_applied"] == 1
    assert metrics["credentials_revoked"] == 1
