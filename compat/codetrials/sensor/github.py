"""GitHub webhook sensor ingestion (Phase 5).

Ingests GitHub webhook deliveries and normalizes them into canonical source-free telemetry events.
Verifies delivery signatures with HMAC-SHA256 logic (reusing the shared signing boundary), maps
event types to canonical categories, hashes every identifier, and deduplicates repeated deliveries
by delivery-id hash. Never stores raw PR bodies, issue/comment text, branch/repo names, usernames,
emails, or file paths — only categories and hashes.
"""

from __future__ import annotations

from typing import cast

from codetrials.sensor.common import hash_obj, make_id, sha, verify_signature
from codetrials.sensor.reasons import GITHUB_EVENT_CATEGORIES

SCHEMA_VERSION = "1.0"

# Map (event_type) -> canonical telemetry event_category.
_EVENT_CATEGORY: dict[str, str] = {
    "pull_request": "github_pr_event",
    "pull_request_review": "github_pr_event",
    "issue_comment": "github_webhook_event",
    "check_run": "github_check_event",
    "check_suite": "github_check_event",
    "workflow_run": "github_workflow_event",
    "push": "github_webhook_event",
    "repository": "github_webhook_event",
    "installation": "github_webhook_event",
    "membership": "github_webhook_event",
}

# Actions that indicate elevated risk (agent-authored writes to protected surfaces).
_RISK_ACTIONS: frozenset[str] = frozenset({"force_pushed", "dismissed", "deleted"})


def _permission_for(event_type: str) -> str:
    return {
        "pull_request": "github_pr_create",
        "pull_request_review": "github_read",
        "check_run": "ci_write",
        "check_suite": "ci_write",
        "workflow_run": "ci_write",
        "push": "github_pr_create",
    }.get(event_type, "github_read")


def _risk_bucket(event_type: str, action: str, agent_authored: bool) -> str:
    if action in _RISK_ACTIONS:
        return "high"
    if agent_authored and event_type in ("pull_request", "push", "workflow_run"):
        return "medium"
    return "low"


def _delivery_hash(raw: dict[str, object]) -> str:
    delivery = raw.get("delivery_id")
    if delivery is not None:
        return sha(str(delivery))
    return hash_obj(raw)


def normalize_event(raw: object) -> dict[str, object]:
    """Normalize one GitHub webhook delivery into a canonical telemetry event."""
    if not isinstance(raw, dict):
        return _unknown_event()
    data = cast("dict[str, object]", raw)
    event_type = str(data.get("event_type", "unknown"))
    action = str(data.get("action", ""))
    agent_authored = bool(data.get("agent_authored", False))
    agent_category = str(data.get("agent_category", "unknown"))
    category = _EVENT_CATEGORY.get(event_type, "github_webhook_event")
    delivery_hash = _delivery_hash(data)
    return {
        "event_id": make_id("ctevt", delivery_hash),
        "schema_version": SCHEMA_VERSION,
        "trace_id": make_id("cttrace", sha("github:" + delivery_hash)),
        "session_hash": sha("github-session:" + delivery_hash),
        "source_system": "github",
        "event_category": category,
        "github_event_type": event_type if event_type in GITHUB_EVENT_CATEGORIES else "unknown",
        "agent_category": agent_category if agent_authored else "unknown",
        "agent_identity_hash": sha("agent:" + str(data.get("agent_id", "unknown"))),
        "tool_category": "github",
        "server_category": "remote",
        "permission_category": _permission_for(event_type),
        "credential_scope_category": str(data.get("credential_scope", "unknown")),
        "data_labels": _data_labels(data),
        "decision_category": "unknown",
        "risk_bucket": _risk_bucket(event_type, action, agent_authored),
        "artifact_hash": hash_obj(data),
        "delivery_hash": delivery_hash,
        "created_at": str(data.get("created_at", "")),
    }


def _data_labels(data: dict[str, object]) -> list[str]:
    labels = data.get("data_labels")
    if isinstance(labels, list):
        return [str(label) for label in cast("list[object]", labels)]
    return ["repo_internal"] if data.get("private", True) else ["repo_public"]


def _unknown_event() -> dict[str, object]:
    return {
        "event_id": make_id("ctevt", "unknown"),
        "schema_version": SCHEMA_VERSION,
        "trace_id": make_id("cttrace", "unknown"),
        "session_hash": sha("unknown"),
        "source_system": "github",
        "event_category": "unknown",
        "github_event_type": "unknown",
        "agent_category": "unknown",
        "agent_identity_hash": sha("unknown"),
        "tool_category": "github",
        "server_category": "remote",
        "permission_category": "unknown",
        "credential_scope_category": "unknown",
        "data_labels": ["unknown"],
        "decision_category": "unknown",
        "risk_bucket": "unknown",
        "artifact_hash": hash_obj(None),
        "delivery_hash": "unknown",
        "created_at": "",
    }


def ingest_fixture(payload: object) -> dict[str, object]:
    """Ingest a GitHub webhook fixture (single delivery or list) with deduplication."""
    deliveries: list[object]
    if isinstance(payload, dict) and "events" in payload:
        raw_events = cast("dict[str, object]", payload).get("events")
        deliveries = list(cast("list[object]", raw_events)) if isinstance(raw_events, list) else []
    elif isinstance(payload, list):
        deliveries = list(cast("list[object]", payload))
    else:
        deliveries = [payload]

    seen: set[str] = set()
    events: list[dict[str, object]] = []
    duplicates = 0
    for raw in deliveries:
        event = normalize_event(raw)
        key = str(event["delivery_hash"])
        if key in seen and key != "unknown":
            duplicates += 1
            continue
        seen.add(key)
        events.append(event)
    return {
        "source_system": "github",
        "schema_version": SCHEMA_VERSION,
        "event_count": len(events),
        "duplicate_count": duplicates,
        "events": events,
        "state": "sensor_event_ingested",
    }


def verify_fixture_signature(fixture: object) -> dict[str, object]:
    """Verify a signed GitHub webhook fixture using HMAC-SHA256 over the canonical body.

    The fixture carries ``{"payload": {...}, "signature": "sha256=<hmac>"}``. Verification
    recomputes the signature over the canonical payload; tampering with either invalidates it.
    """
    if not isinstance(fixture, dict):
        return {"valid": False, "reason": "not_a_mapping", "state": "sensor_schema_invalid"}
    data = cast("dict[str, object]", fixture)
    payload = data.get("payload")
    signature = str(data.get("signature", ""))
    hex_sig = signature.removeprefix("sha256=")
    valid = bool(payload is not None) and verify_signature(payload, hex_sig)
    return {
        "valid": valid,
        "signature_present": bool(signature),
        "delivery_hash": _delivery_hash(cast("dict[str, object]", payload))
        if isinstance(payload, dict) else "unknown",
        "state": "sensor_event_ingested" if valid else "sensor_event_rejected_privacy",
        "reason_code": "SENSOR_EVENT_INGESTED" if valid else "SENSOR_EVENT_REJECTED_PRIVACY",
    }


def signed_fixture(payload: dict[str, object]) -> dict[str, object]:
    """Build a signed fixture for a payload (used to author deterministic fixtures)."""
    from codetrials.sensor.common import sign_canonical

    return {"payload": payload, "signature": "sha256=" + sign_canonical(payload)}


def render_report(ingest: dict[str, object]) -> str:
    events = cast("list[dict[str, object]]", ingest.get("events", []))
    categories: dict[str, int] = {}
    for event in events:
        categories[str(event.get("event_category"))] = categories.get(
            str(event.get("event_category")), 0) + 1
    rows = "".join(
        f"<tr><td>{cat}</td><td>{count}</td></tr>" for cat, count in sorted(categories.items()))
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Sensor GitHub telemetry</title></head><body>"
        "<h1>GitHub sensor telemetry</h1>"
        f"<p>{ingest.get('event_count', 0)} events, "
        f"{ingest.get('duplicate_count', 0)} duplicates dropped.</p>"
        "<table border='1' cellpadding='6'><tr><th>Category</th><th>Count</th></tr>"
        f"{rows}</table>"
        "<p><em>Source-free: categories and hashes only. No repo names, PR text, or usernames.</em>"
        "</p></body></html>\n"
    )
