# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 25-26: SOC/SIEM export and incident feedback."""

from __future__ import annotations

import json

import yaml

from codetrials.adr.common import find_forbidden_keys
from codetrials.adr.correlate import correlate
from codetrials.adr.engine import run_detections
from codetrials.adr.export import EXPORT_FORMATS, build_alert, render_alert
from codetrials.adr.feedback import build_incident_feedback, explain_feedback
from codetrials.adr.incidents import build_incidents
from codetrials.adr.packs import build_pack
from codetrials.adr.score import score_run


def _incidents(*signals: str) -> dict[str, object]:
    sessions = [{"session_id": "s1", "agent_identity_hash": "a1",
                 "public_safe_summary": "s1: t", "signals": list(signals),
                 "password": "hunter2"}]
    results = run_detections(sessions, build_pack("strict-security"))
    return build_incidents(correlate(results, sessions), results)


# --- export -----------------------------------------------------------------

def test_all_formats_render_and_safe() -> None:
    incidents = _incidents("secret_to_network_flow")
    alert = build_alert(incidents, score_run({}), None)
    assert find_forbidden_keys(alert) == []
    for fmt in EXPORT_FORMATS:
        text = render_alert(alert, fmt)
        assert text
        assert "hunter2" not in text


def test_generic_json_parses() -> None:
    alert = build_alert(_incidents("secret_to_network_flow"))
    data = json.loads(render_alert(alert, "generic-json"))
    assert data["kind"] == "adr_alert"


def test_splunk_hec_shape() -> None:
    alert = build_alert(_incidents("secret_to_network_flow"))
    data = json.loads(render_alert(alert, "splunk-hec"))
    assert data["sourcetype"] == "codetrials:adr:alert"
    assert "event" in data


def test_elastic_shape() -> None:
    alert = build_alert(_incidents("secret_to_network_flow"))
    data = json.loads(render_alert(alert, "elastic"))
    assert data["event"]["module"] == "codetrials_adr"


def test_sigma_is_yaml_rule() -> None:
    alert = build_alert(_incidents("secret_to_network_flow"))
    text = render_alert(alert, "sigma")
    rule = yaml.safe_load(text)
    assert "title" in rule
    assert "detection" in rule
    assert rule["level"] in ("critical", "high", "medium", "low", "informational")


def test_markdown_alert() -> None:
    alert = build_alert(_incidents("secret_to_network_flow"))
    text = render_alert(alert, "markdown")
    assert "CodeTrials ADR alert" in text


# --- feedback ---------------------------------------------------------------

def test_critical_incident_feedback() -> None:
    feedback = build_incident_feedback(_incidents("secret_to_network_flow"))
    assert feedback["state"] == "critical"
    assert feedback["aggregate_only"] is True
    updates = feedback["recommended_policy_updates"]
    assert any(u["target_system"] == "gateway" for u in updates)
    assert find_forbidden_keys(feedback) == []


def test_no_incident_feedback() -> None:
    feedback = build_incident_feedback({"incidents": []})
    assert feedback["state"] == "no_incident"
    assert feedback["incident_count"] == 0


def test_feedback_privacy_and_explain() -> None:
    feedback = build_incident_feedback(_incidents("skillchain_malicious_skill_used"
                                                  if False else "revoked_skill_used"))
    assert "hunter2" not in json.dumps(feedback)
    info = explain_feedback(feedback)
    assert "skillchain" in info["target_systems"]
