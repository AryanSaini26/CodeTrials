# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 3-4: console state schema, builder, and summary models."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.console.common import find_forbidden_keys, sign_canonical
from codetrials.console.evidence import build_evidence, verify_linked_proofs
from codetrials.console.incidents import build_incidents
from codetrials.console.schema import (
    TOP_LEVEL_FIELDS,
    explain_state,
    export_state_schema,
    validate_state,
    validate_state_schema,
)
from codetrials.console.sessions import build_sessions
from codetrials.console.setup import build_setup
from codetrials.console.state import build_state
from codetrials.console.trust import build_trust


def _signed(payload: dict[str, object]) -> dict[str, object]:
    body = {k: v for k, v in payload.items() if k != "signature"}
    return {**body, "signature": sign_canonical(body)}


def _store(events: list[dict[str, object]]) -> str:
    from codetrials.sensor.event_store import build_store

    return build_store(events)


def _event(session: str, risk: str) -> dict[str, object]:
    return {
        "event_id": f"ctevt_{session}_{risk}", "schema_version": "1.0", "trace_id": f"t_{session}",
        "session_hash": session, "source_system": "mcp", "event_category": "mcp_tool_call",
        "agent_category": "claude_code", "agent_identity_hash": "a", "tool_category": "network",
        "server_category": "remote", "permission_category": "network_access",
        "credential_scope_category": "read_only", "data_labels": ["repo_internal"],
        "decision_category": "allow", "risk_bucket": risk, "artifact_hash": "h",
        "created_at": "2026-07-09T00:00:00Z",
    }


# --- schema ---------------------------------------------------------------


def test_schema_export_and_validate() -> None:
    schema = export_state_schema()
    ok, errors = validate_state_schema(schema)
    assert ok, errors
    assert set(schema["required"]) == set(TOP_LEVEL_FIELDS)
    assert find_forbidden_keys(schema) == []


def test_state_validation() -> None:
    good = {field: ({} if field in ("setup", "trust", "evidence", "privacy", "proofs") else [])
            for field in TOP_LEVEL_FIELDS}
    good["schema_version"] = "1.0"
    good["generated_at"] = "2026-07-09T00:00:00Z"
    assert validate_state(good)["valid"] is True
    bad = dict(good)
    del bad["setup"]
    assert validate_state(bad)["missing"] == ["setup"]
    wrong = dict(good)
    wrong["sessions"] = {}
    assert "sessions" in validate_state(wrong)["invalid"]
    assert "valid" in explain_state(good)


# --- summaries ------------------------------------------------------------


def test_setup_summary_states() -> None:
    healthy = build_setup({"sensor": {"sensor-privacy-policy.yaml": "x",
                                       "sensor-event-store.jsonl": "a\n",
                                       "github-events.json": {}, "mcp-events.json": {},
                                       "ci-events.json": {}, "gateway-sensor-feed.json": {},
                                       "adr-sensor-feed.json": {}, "trust-sensor-feed.json": {}},
                           "pilot": {"present": True}, "readiness": {"present": True},
                           "enterprise": {"github-app-manifest.json": {}}})
    assert healthy["overall_status"] == "console_setup_ready"
    empty = build_setup({})
    assert empty["overall_status"] == "console_setup_incomplete"
    assert empty["missing_count"] > 0
    assert empty["recommended_actions"]


def test_sessions_risk_sorting_and_privacy() -> None:
    events = [_event("s1", "low"), _event("s2", "critical"), _event("s3", "medium")]
    sessions = build_sessions({"sensor": {"sensor-event-store.jsonl": _store(events)}})
    assert [s["risk_bucket"] for s in sessions] == ["critical", "medium", "low"]
    assert find_forbidden_keys(sessions) == []
    assert build_sessions({}) == []


def test_incidents_critical_first() -> None:
    incidents = build_incidents({"adr": {"adr-incidents.json": {"incidents": [
        {"incident_id": "i1", "category": "data_exfil", "severity": "low", "status": "open"},
        {"incident_id": "i2", "category": "priv_esc", "severity": "critical", "status": "open"},
    ]}}})
    assert incidents[0]["severity_bucket"] == "critical"
    assert find_forbidden_keys(incidents) == []
    assert build_incidents({}) == []


def test_trust_summary() -> None:
    trust = build_trust({"trust": {
        "trust-score.json": {"overall_bucket": "medium"},
        "gap-analysis.json": {"gaps": [{"severity": "critical"}, {"severity": "low"}]},
        "framework-map.json": {"framework_category": "iso_42001"},
        "questionnaire-answers.md": "x", "trust-proof.json": {}}})
    assert trust["trust_score_bucket"] == "medium"
    assert trust["gap_count"] == 2
    assert trust["critical_gap_count"] == 1
    assert trust["overall_status"] == "console_trust_ready"
    assert build_trust({})["overall_status"] == "console_trust_incomplete"


def test_linked_proof_verification_generic() -> None:
    valid_proof = _signed({"proof_id": "ctsensorpf_1", "sensor_state": "sensor_ready"})
    tampered = {**valid_proof, "sensor_state": "changed"}
    result = verify_linked_proofs({"sensor": {"sensor-proof.json": valid_proof},
                                   "adr": {"adr-proof.json": tampered}})
    assert result["results"]["sensor"] == "valid"
    assert result["results"]["adr"] == "invalid"
    assert result["state"] == "console_proofs_invalid"
    assert find_forbidden_keys(result) == []


def test_evidence_summary_missing_proofs() -> None:
    evidence = build_evidence({"sensor": {"sensor-event-store.jsonl": "a\nb\n",
                                          "replay-result.json": {"replay_status": "complete"},
                                          "otel-export.json": {}}})
    assert evidence["event_store_status"] == "valid"
    assert evidence["replay_status"] == "complete"
    assert evidence["adr_proof_status"] == "missing"


# --- builder --------------------------------------------------------------


def test_build_state_from_disk(tmp_path: Path) -> None:
    base = tmp_path / ".codetrials"
    sensor_latest = base / "sensor" / "latest"
    sensor_latest.mkdir(parents=True)
    (sensor_latest / "sensor-event-store.jsonl").write_text(
        _store([_event("s1", "high")]), encoding="utf-8")
    (sensor_latest / "sensor-proof.json").write_text(
        json.dumps(_signed({"proof_id": "ctsensorpf_x", "sensor_state": "ready"})),
        encoding="utf-8")
    state = build_state(base)
    assert validate_state(state)["valid"]
    assert len(state["sessions"]) == 1
    assert state["proofs"]["results"]["sensor"] == "valid"
    assert find_forbidden_keys(state) == []
    # missing optional systems are warnings, not failures
    assert state["privacy"]["warnings"]


def test_build_state_handles_empty(tmp_path: Path) -> None:
    base = tmp_path / ".codetrials"
    base.mkdir()
    state = build_state(base)
    assert validate_state(state)["valid"]
    assert state["sessions"] == []
    assert state["recommended_next_actions"]
