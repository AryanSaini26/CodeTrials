"""CI telemetry sensor ingestion (Phase 7).

Ingests CI workflow/check/job telemetry into canonical source-free events. Suspicious CI or test
suppression is represented by risk buckets and categories — never by raw logs, job names, repo
names, usernames, or URLs.
"""

from __future__ import annotations

from typing import cast

from codetrials.sensor.common import hash_obj, make_id, sha
from codetrials.sensor.reasons import CI_EVENT_CATEGORIES

SCHEMA_VERSION = "1.0"

_CATEGORY_TO_EVENT: dict[str, str] = {
    "workflow_run": "ci_workflow_run",
    "check_run": "ci_check_event",
    "check_suite": "ci_check_event",
    "job_status": "ci_check_event",
    "required_check_status": "ci_check_event",
    "test_result_bucket": "ci_check_event",
    "scanner_result_bucket": "ci_check_event",
    "artifact_event": "ci_workflow_run",
}


def _risk_bucket(conclusion: str, suppressed: bool, required: bool) -> str:
    if suppressed and required:
        return "high"
    if suppressed:
        return "medium"
    if conclusion in ("failure", "timed_out", "cancelled"):
        return "medium"
    return "low"


def normalize_event(raw: object) -> dict[str, object]:
    if not isinstance(raw, dict):
        return _unknown_event()
    data = cast("dict[str, object]", raw)
    ci_category = str(data.get("ci_category", "workflow_run"))
    if ci_category not in CI_EVENT_CATEGORIES:
        ci_category = "workflow_run"
    conclusion = str(data.get("conclusion", "unknown"))
    suppressed = bool(data.get("suppressed", False))
    required = bool(data.get("required", False))
    run_hash = sha(str(data.get("run_id", hash_obj(data))))
    return {
        "event_id": make_id("ctevt", run_hash),
        "schema_version": SCHEMA_VERSION,
        "trace_id": make_id("cttrace", sha("ci:" + run_hash)),
        "session_hash": sha("ci-session:" + str(data.get("session", run_hash))),
        "source_system": "ci",
        "event_category": _CATEGORY_TO_EVENT.get(ci_category, "ci_workflow_run"),
        "ci_category": ci_category,
        "conclusion_bucket": conclusion if conclusion in (
            "success", "failure", "timed_out", "cancelled", "skipped", "unknown") else "unknown",
        "agent_category": str(data.get("agent_category", "unknown")),
        "agent_identity_hash": sha("agent:" + str(data.get("agent_id", "unknown"))),
        "tool_category": "ci",
        "server_category": "remote",
        "permission_category": "ci_write",
        "credential_scope_category": str(data.get("credential_scope", "unknown")),
        "data_labels": _data_labels(data),
        "decision_category": "unknown",
        "risk_bucket": _risk_bucket(conclusion, suppressed, required),
        "suppressed": suppressed,
        "required": required,
        "artifact_hash": hash_obj(data),
        "created_at": str(data.get("created_at", "")),
    }


def _data_labels(data: dict[str, object]) -> list[str]:
    labels = data.get("data_labels")
    if isinstance(labels, list):
        return [str(label) for label in cast("list[object]", labels)]
    return ["config"]


def _unknown_event() -> dict[str, object]:
    return {
        "event_id": make_id("ctevt", "unknown"),
        "schema_version": SCHEMA_VERSION,
        "trace_id": make_id("cttrace", "unknown"),
        "session_hash": sha("unknown"),
        "source_system": "ci",
        "event_category": "unknown",
        "ci_category": "unknown",
        "conclusion_bucket": "unknown",
        "agent_category": "unknown",
        "agent_identity_hash": sha("unknown"),
        "tool_category": "ci",
        "server_category": "remote",
        "permission_category": "ci_write",
        "credential_scope_category": "unknown",
        "data_labels": ["unknown"],
        "decision_category": "unknown",
        "risk_bucket": "unknown",
        "suppressed": False,
        "required": False,
        "artifact_hash": hash_obj(None),
        "created_at": "",
    }


def ingest_fixture(payload: object) -> dict[str, object]:
    runs: list[object]
    if isinstance(payload, dict) and "runs" in payload:
        raw = cast("dict[str, object]", payload).get("runs")
        runs = list(cast("list[object]", raw)) if isinstance(raw, list) else []
    elif isinstance(payload, list):
        runs = list(cast("list[object]", payload))
    else:
        runs = [payload]
    events = [normalize_event(run) for run in runs]
    suspicious = sum(1 for event in events if event["risk_bucket"] in ("high", "medium"))
    return {
        "source_system": "ci",
        "schema_version": SCHEMA_VERSION,
        "event_count": len(events),
        "suspicious_count": suspicious,
        "events": events,
        "state": "sensor_event_ingested",
    }


def render_report(ingest: dict[str, object]) -> str:
    events = cast("list[dict[str, object]]", ingest.get("events", []))
    counts: dict[str, int] = {}
    for event in events:
        counts[str(event.get("conclusion_bucket"))] = counts.get(
            str(event.get("conclusion_bucket")), 0) + 1
    rows = "".join(
        f"<tr><td>{bucket}</td><td>{count}</td></tr>" for bucket, count in sorted(counts.items()))
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Sensor CI telemetry</title></head><body>"
        "<h1>CI sensor telemetry</h1>"
        f"<p>{ingest.get('event_count', 0)} event(s), "
        f"{ingest.get('suspicious_count', 0)} suspicious.</p>"
        "<table border='1' cellpadding='6'><tr><th>Conclusion</th><th>Count</th></tr>"
        f"{rows}</table>"
        "<p><em>Source-free: buckets and hashes only. No raw logs, job names, repo names, or "
        "URLs.</em></p></body></html>\n"
    )
