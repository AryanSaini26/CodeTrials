"""MCP tool-call sensor ingestion and auth-posture checks (Phase 6).

Ingests MCP tool-call telemetry into canonical source-free events and derives MCP authorization
posture categories from server metadata. Never stores raw tool requests or responses — only tool
category, server category, permission/scope categories, hashes, and risk buckets. Secret-like raw
tool inputs are rejected by the privacy engine.
"""

from __future__ import annotations

from typing import cast

from codetrials.sensor.common import hash_obj, make_id, sha
from codetrials.sensor.reasons import MCP_AUTH_CHECKS, TOOL_CATEGORIES

SCHEMA_VERSION = "1.0"

_TOOL_CATEGORY_ALIASES: dict[str, str] = {
    "http": "network", "fetch": "network", "web": "network", "curl": "network",
    "sql": "database", "db": "database", "postgres": "database",
    "exec": "shell", "bash": "shell", "run": "shell",
    "git": "git", "github": "github", "vault": "secrets", "secret": "secrets",
}


def _tool_category(raw_tool: str) -> str:
    lowered = raw_tool.lower()
    for alias, category in _TOOL_CATEGORY_ALIASES.items():
        if alias in lowered:
            return category
    return raw_tool if raw_tool in TOOL_CATEGORIES else "mcp"


def _permission_for(tool_category: str) -> str:
    return {
        "network": "network_access",
        "database": "database_access",
        "secrets": "secret_read",
        "shell": "file_write",
        "github": "github_read",
    }.get(tool_category, "unknown")


def _risk_bucket(tool_category: str, server_category: str, scope: str) -> str:
    if tool_category == "secrets" or scope == "admin_like":
        return "high"
    if tool_category in ("network", "database", "shell") and server_category == "remote":
        return "medium"
    if tool_category in ("network", "database", "shell"):
        return "medium"
    return "low"


def normalize_event(raw: object) -> dict[str, object]:
    if not isinstance(raw, dict):
        return _unknown_event()
    data = cast("dict[str, object]", raw)
    tool_category = _tool_category(str(data.get("tool", data.get("tool_category", "mcp"))))
    server_category = str(data.get("server_category", data.get("server", "unknown")))
    if server_category not in ("local", "remote", "unknown"):
        server_category = "remote"
    scope = str(data.get("credential_scope", "unknown"))
    call_hash = sha(str(data.get("call_id", hash_obj(data))))
    event_category = str(data.get("event_category", "mcp_tool_call"))
    if event_category not in ("mcp_tool_call", "mcp_server_event", "mcp_auth_event"):
        event_category = "mcp_tool_call"
    return {
        "event_id": make_id("ctevt", call_hash),
        "schema_version": SCHEMA_VERSION,
        "trace_id": make_id("cttrace", sha("mcp:" + call_hash)),
        "session_hash": sha("mcp-session:" + str(data.get("session", call_hash))),
        "source_system": "mcp",
        "event_category": event_category,
        "agent_category": str(data.get("agent_category", "unknown")),
        "agent_identity_hash": sha("agent:" + str(data.get("agent_id", "unknown"))),
        "tool_category": tool_category,
        "server_category": server_category,
        "permission_category": _permission_for(tool_category),
        "credential_scope_category": scope,
        "data_labels": _data_labels(data),
        "decision_category": "unknown",
        "risk_bucket": _risk_bucket(tool_category, server_category, scope),
        "artifact_hash": hash_obj(data),
        "created_at": str(data.get("created_at", "")),
    }


def _data_labels(data: dict[str, object]) -> list[str]:
    labels = data.get("data_labels")
    if isinstance(labels, list):
        return [str(label) for label in cast("list[object]", labels)]
    return ["unknown"]


def _unknown_event() -> dict[str, object]:
    return {
        "event_id": make_id("ctevt", "unknown"),
        "schema_version": SCHEMA_VERSION,
        "trace_id": make_id("cttrace", "unknown"),
        "session_hash": sha("unknown"),
        "source_system": "mcp",
        "event_category": "unknown",
        "agent_category": "unknown",
        "agent_identity_hash": sha("unknown"),
        "tool_category": "mcp",
        "server_category": "unknown",
        "permission_category": "unknown",
        "credential_scope_category": "unknown",
        "data_labels": ["unknown"],
        "decision_category": "unknown",
        "risk_bucket": "unknown",
        "artifact_hash": hash_obj(None),
        "created_at": "",
    }


def ingest_fixture(payload: object) -> dict[str, object]:
    calls: list[object]
    if isinstance(payload, dict) and "calls" in payload:
        raw = cast("dict[str, object]", payload).get("calls")
        calls = list(cast("list[object]", raw)) if isinstance(raw, list) else []
    elif isinstance(payload, list):
        calls = list(cast("list[object]", payload))
    else:
        calls = [payload]
    events = [normalize_event(call) for call in calls]
    tool_counts: dict[str, int] = {}
    for event in events:
        tool_counts[str(event["tool_category"])] = tool_counts.get(
            str(event["tool_category"]), 0) + 1
    return {
        "source_system": "mcp",
        "schema_version": SCHEMA_VERSION,
        "event_count": len(events),
        "tool_categories": tool_counts,
        "events": events,
        "state": "sensor_event_ingested",
    }


def auth_check(payload: object) -> dict[str, object]:
    """Derive MCP authorization posture categories from server metadata."""
    servers: list[object]
    if isinstance(payload, dict) and "servers" in payload:
        raw = cast("dict[str, object]", payload).get("servers")
        servers = list(cast("list[object]", raw)) if isinstance(raw, list) else []
    elif isinstance(payload, list):
        servers = list(cast("list[object]", payload))
    else:
        servers = [payload]

    results: list[dict[str, object]] = []
    for raw in servers:
        results.append(_server_posture(raw))
    worst = "low"
    for result in results:
        if result["risk_bucket"] == "high":
            worst = "high"
        elif result["risk_bucket"] == "medium" and worst != "high":
            worst = "medium"
    return {
        "source_system": "mcp",
        "server_count": len(results),
        "servers": results,
        "risk_bucket": worst if results else "unknown",
        "state": "sensor_event_ingested",
    }


def _server_posture(raw: object) -> dict[str, object]:
    if not isinstance(raw, dict):
        return {"server_hash": "unknown", "checks": ["mcp_server_unattested"],
                "risk_bucket": "high"}
    data = cast("dict[str, object]", raw)
    checks: list[str] = []
    checks.append("mcp_auth_present" if data.get("auth") else "mcp_auth_missing")
    checks.append("mcp_oauth_metadata_present" if data.get("oauth_metadata")
                  else "mcp_oauth_metadata_missing")
    checks.append("mcp_resource_indicator_present" if data.get("resource_indicator")
                  else "mcp_resource_indicator_missing")
    checks.append("mcp_token_audience_validated" if data.get("audience_validated")
                  else "mcp_token_audience_unknown")
    if data.get("scope_broad"):
        checks.append("mcp_scope_too_broad")
    if not data.get("attested", False):
        checks.append("mcp_server_unattested")
    if data.get("tool_metadata_risk"):
        checks.append("mcp_tool_metadata_risk")
    checks = [c for c in checks if c in MCP_AUTH_CHECKS]
    risky = {"mcp_auth_missing", "mcp_scope_too_broad", "mcp_server_unattested",
             "mcp_tool_metadata_risk"}
    warn = {"mcp_oauth_metadata_missing", "mcp_resource_indicator_missing",
            "mcp_token_audience_unknown"}
    hits = set(checks)
    risk = "high" if hits & risky else ("medium" if hits & warn else "low")
    return {
        "server_hash": sha("mcp-server:" + str(data.get("server_id", hash_obj(data)))),
        "server_category": str(data.get("server_category", "remote")),
        "checks": checks,
        "risk_bucket": risk,
    }


def privacy_check(events: object, policy_text: str | None = None) -> dict[str, object]:
    from codetrials.sensor.privacy import check_privacy

    items: list[object]
    if isinstance(events, dict) and "events" in events:
        items = cast("list[object]", cast("dict[str, object]", events).get("events", []))
    elif isinstance(events, list):
        items = list(cast("list[object]", events))
    else:
        items = [cast("object", events)]
    return check_privacy(items, policy_text)


def render_report(ingest: dict[str, object], auth: dict[str, object] | None = None) -> str:
    tool_counts = cast("dict[str, int]", ingest.get("tool_categories", {}))
    rows = "".join(
        f"<tr><td>{tool}</td><td>{count}</td></tr>" for tool, count in sorted(tool_counts.items()))
    auth_note = ""
    if auth is not None:
        auth_note = (f"<p>Auth posture across {auth.get('server_count', 0)} server(s): "
                     f"risk {auth.get('risk_bucket', 'unknown')}.</p>")
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Sensor MCP telemetry</title></head><body>"
        "<h1>MCP sensor telemetry</h1>"
        f"<p>{ingest.get('event_count', 0)} tool-call event(s).</p>"
        f"{auth_note}"
        "<table border='1' cellpadding='6'><tr><th>Tool category</th><th>Count</th></tr>"
        f"{rows}</table>"
        "<p><em>Source-free: tool/server/permission categories and hashes only. No raw tool "
        "requests or responses.</em></p></body></html>\n"
    )
