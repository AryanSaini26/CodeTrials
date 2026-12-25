"""ADR feed adapter for source-free pilot telemetry."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import cast

from codetrials.adr.common import hash_obj
from codetrials.adr.sessions import build_sessions, sessions_bundle
from codetrials.pilot.privacy import build_policy, check_telemetry
from codetrials.pilot.runtime_store import public_safe
from codetrials.pilot.telemetry_normalizer import load_normalized, validate_normalized

SCHEMA_VERSION = "2.7"
_SECRET_LABELS = frozenset({"secret_like", "credential_like"})
_SENSITIVE_LABELS = frozenset({
    "customer_sensitive",
    "production_sensitive",
    "payment_sensitive",
    "auth_sensitive",
    "incident_sensitive",
    "source_sensitive",
    "unknown_sensitive",
})


def _normalized_path(source: Path) -> Path:
    return source / "normalized-telemetry.json" if source.is_dir() else source


def _labels(event: dict[str, object]) -> list[str]:
    raw = event.get("data_labels")
    if not isinstance(raw, list):
        return ["unknown_sensitive"]
    labels = [str(item) for item in cast(list[object], raw)]
    return labels or ["unknown_sensitive"]


def _categories(event: dict[str, object]) -> list[str]:
    categories = [str(event.get("event_category", "unknown"))]
    labels = set(_labels(event))
    tool = str(event.get("tool_category", "unknown"))
    permission = str(event.get("permission_category", "unknown"))
    risk = str(event.get("risk_bucket", "unknown"))
    decision = str(event.get("decision_category", "unknown"))
    if decision in {"blocked", "block", "denied"}:
        categories.append("policy_missing_default_allow")
    if tool == "network" and labels & _SECRET_LABELS:
        categories.append("secret_to_network")
        if "credential_like" in labels:
            categories.append("credential_network_flow")
    elif tool == "network" and labels & _SENSITIVE_LABELS:
        categories.append("unknown_sensitive_external")
    if permission == "secret_read":
        categories.append("secret_like")
    if permission == "unknown" or tool == "unknown":
        categories.append("unknown_agent")
    if risk in {"high", "critical"}:
        categories.append("sensitive_no_approval")
    elif risk == "medium":
        categories.append("collect_more_evidence")
    return sorted(set(categories))


def _event_projection(event: dict[str, object]) -> dict[str, object]:
    labels = _labels(event)
    permission = str(event.get("permission_category", "unknown"))
    return {
        "event_id": str(event.get("event_id", "unknown")),
        "agent_identity_hash": str(event.get("agent_identity_hash", "unknown")),
        "session_hash": str(event.get("session_hash", "")),
        "event_category": str(event.get("event_category", "unknown")),
        "tool_category": str(event.get("tool_category", "unknown")),
        "data_label": labels[0],
        "data_labels": labels,
        "credential_scope_category": permission,
        "policy_decision": str(event.get("decision_category", "unknown")),
        "gateway_decision": str(event.get("decision_category", "unknown")),
        "risk_bucket": str(event.get("risk_bucket", "unknown")),
        "categories": _categories(event),
        "artifact_hash": str(event.get("artifact_hash", hash_obj(event))),
        "public_safe_summary": (
            f"pilot {event.get('event_category', 'unknown')}: {permission}, {labels[0]}"),
    }


def build_adr_projection(source: Path) -> dict[str, object]:
    """Build the ADR telemetry projection for a pilot runtime directory or normalized file."""
    path = _normalized_path(source)
    document = load_normalized(path)
    errors = validate_normalized(document)
    if errors:
        raise ValueError("; ".join(errors))
    privacy = check_telemetry(document, build_policy("source-free"))
    if not privacy["valid"]:
        raise ValueError("normalized telemetry failed source-free privacy policy")
    events = cast(list[dict[str, object]], document.get("events", []) or [])
    projected_events = [_event_projection(event) for event in events]
    categories = sorted({
        category
        for event in projected_events
        for category in cast(list[str], event.get("categories", []) or [])
    })
    risk_counts = Counter(str(event.get("risk_bucket", "unknown")) for event in projected_events)
    projection: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "adr_pilot_telemetry",
        "source": "pilot",
        "present": True,
        "status": "present",
        "event_count": len(projected_events),
        "categories": categories,
        "risk_counts": dict(sorted(risk_counts.items())),
        "artifact_hashes": [str(event["artifact_hash"]) for event in projected_events][:64],
        "projection": {
            "events": projected_events,
            "categories": categories,
        },
        "public_safe_summary": (
            f"pilot ADR telemetry: {len(projected_events)} event(s), "
            f"{len(categories)} categories"),
    }
    if not public_safe(projection):  # pragma: no cover - defensive
        raise ValueError("ADR pilot projection contains forbidden private fields")
    return projection


def write_adr_projection(source: Path, out: Path) -> dict[str, object]:
    projection = build_adr_projection(source)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(projection, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return projection


def _single_event_projection(
    projection: dict[str, object],
    event: dict[str, object],
) -> dict[str, object]:
    categories = cast(list[str], event.get("categories", []) or [])
    return {
        **projection,
        "event_count": 1,
        "categories": categories,
        "artifact_hashes": [str(event.get("artifact_hash", ""))],
        "projection": {
            "events": [event],
            "categories": categories,
        },
        "public_safe_summary": "pilot ADR telemetry: 1 event",
    }


def _sessions_from_projection(projection: dict[str, object]) -> list[dict[str, object]]:
    payload = projection.get("projection", {})
    if not isinstance(payload, dict):
        return build_sessions({"pilot": projection})
    projection_payload = cast(dict[str, object], payload)
    events = projection_payload.get("events", [])
    if not isinstance(events, list):
        return build_sessions({"pilot": projection})
    sessions: list[dict[str, object]] = []
    for raw_event in cast(list[object], events):
        if not isinstance(raw_event, dict):
            continue
        single = _single_event_projection(projection, cast(dict[str, object], raw_event))
        sessions.extend(build_sessions({"pilot": single}))
    return sessions or build_sessions({"pilot": projection})


def build_adr_feed(source: Path, out: Path) -> dict[str, object]:
    """Build and write a complete ADR pilot feed with derived sessions."""
    projection = build_adr_projection(source)
    sessions = _sessions_from_projection(projection)
    bundle = sessions_bundle(sessions)
    signal_counts = Counter(
        signal
        for session in sessions
        for signal in cast(list[str], session.get("signals", []) or [])
    )
    feed: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "adr_pilot_feed",
        "source": "pilot_normalized_telemetry",
        "telemetry": projection,
        "agent_sessions": bundle,
        "signal_counts": dict(sorted(signal_counts.items())),
        "privacy": "source-free; categories, buckets, hashes, decisions, and session signals only",
        "public_safe_summary": (
            f"ADR pilot feed generated {bundle['session_count']} session(s)"),
    }
    if not public_safe(feed):  # pragma: no cover - defensive
        raise ValueError("ADR pilot feed contains forbidden private fields")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(feed, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return feed
