"""Unified source-free telemetry normalization for Production Pilot Runtime."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.pilot.privacy import build_policy, check_telemetry

NORMALIZED_SCHEMA_VERSION = "1.0"
SOURCE_FILENAMES: dict[str, str] = {
    "github": "github-normalized.json",
    "mcp": "mcp-normalized.json",
    "ci": "ci-normalized.json",
    "agent": "agent-normalized.json",
}
REQUIRED_FIELDS: tuple[str, ...] = (
    "event_id",
    "schema_version",
    "event_category",
    "source_system",
    "agent_identity_hash",
    "session_hash",
    "tool_category",
    "permission_category",
    "data_labels",
    "decision_category",
    "risk_bucket",
    "artifact_hash",
    "created_at",
)


def _hash(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _risk_bucket(source_system: str, event: dict[str, object]) -> str:
    if source_system == "ci":
        if event.get("suspicious_ci_suppression") is True:
            return "high"
        if event.get("status") == "failure":
            return "medium"
    if source_system == "agent" and event.get("outcome") in {"failure", "blocked"}:
        return "medium"
    if source_system == "github" and event.get("agent_like") is True:
        return "medium"
    if source_system == "mcp" and event.get("input_label") in {"unknown_sensitive", "secret_like"}:
        return "high"
    return "low"


def _event_category(source_system: str, event: dict[str, object]) -> str:
    if source_system == "github":
        return "github_event"
    if source_system == "mcp":
        return "mcp_tool_call"
    if source_system == "ci":
        return "ci_event"
    if source_system == "agent":
        return "agent_session"
    return "unknown"


def _agent_hash(source_system: str, event: dict[str, object]) -> str:
    if source_system == "github":
        return _hash(event.get("actor_bucket", "unknown"))
    if source_system == "agent":
        return _hash(event.get("agent_category", "unknown"))
    return _hash("unknown")


def normalize_event(source_system: str, event: dict[str, object], index: int) -> dict[str, object]:
    """Normalize a single source event into the downstream public model."""
    event_category = _event_category(source_system, event)
    artifact_hash = _hash(event)
    labels: list[str] = []
    for key in ("input_label", "output_label"):
        value = event.get(key)
        if isinstance(value, str) and value:
            labels.append(value)
    normalized: dict[str, object] = {
        "event_id": f"ctpilotevt_{_hash([source_system, index, artifact_hash])[:20]}",
        "schema_version": NORMALIZED_SCHEMA_VERSION,
        "event_category": event_category,
        "source_system": source_system if source_system in SOURCE_FILENAMES else "unknown",
        "agent_identity_hash": _agent_hash(source_system, event),
        "session_hash": _hash(event.get("run_hash") or event.get("source_hash") or index),
        "tool_category": str(event.get("tool_category", "unknown")),
        "permission_category": str(event.get("permission_category", "unknown")),
        "data_labels": labels,
        "decision_category": str(event.get("decision_category", "unknown")),
        "risk_bucket": _risk_bucket(source_system, event),
        "artifact_hash": artifact_hash,
        "created_at": _now(),
    }
    return normalized


def _load_events(path: Path) -> list[dict[str, object]]:
    payload_obj: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload_obj, dict):
        raise ValueError(f"{path} must contain a JSON object")
    payload = cast(dict[str, object], payload_obj)
    events_obj = payload.get("events")
    if not isinstance(events_obj, list):
        raise ValueError(f"{path} must contain an events list")
    events: list[dict[str, object]] = []
    for event in cast(list[object], events_obj):
        if not isinstance(event, dict):
            events.append({"event_type": "unknown"})
            continue
        events.append(cast(dict[str, object], event))
    return events


def normalize_sources(sources: dict[str, Path], out: Path) -> dict[str, object]:
    events: list[dict[str, object]] = []
    source_counts: Counter[str] = Counter()
    for source_system, path in sorted(sources.items()):
        for event in _load_events(path):
            normalized = normalize_event(source_system, event, len(events))
            events.append(normalized)
            source_counts[str(normalized["source_system"])] += 1
    document: dict[str, object] = {
        "schema_version": NORMALIZED_SCHEMA_VERSION,
        "event_count": len(events),
        "source_counts": dict(sorted(source_counts.items())),
        "events": events,
        "privacy": "source-free; categories, buckets, hashes, labels, decisions, and risk only",
    }
    privacy = check_telemetry(document, build_policy("source-free"))
    if not privacy["valid"]:
        raise ValueError("normalized telemetry failed source-free privacy check")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return document


def load_normalized(path: Path) -> dict[str, object]:
    payload_obj: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload_obj, dict):
        raise ValueError("normalized telemetry must be a JSON object")
    return cast(dict[str, object], payload_obj)


def validate_normalized(document: dict[str, object]) -> list[str]:
    errors: list[str] = []
    if document.get("schema_version") != NORMALIZED_SCHEMA_VERSION:
        errors.append(f"schema_version must be {NORMALIZED_SCHEMA_VERSION}")
    events_obj = document.get("events")
    if not isinstance(events_obj, list):
        errors.append("events must be a list")
        return errors
    for index, event_obj in enumerate(cast(list[object], events_obj)):
        if not isinstance(event_obj, dict):
            errors.append(f"events[{index}] must be an object")
            continue
        event = cast(dict[str, object], event_obj)
        for field in REQUIRED_FIELDS:
            if field not in event:
                errors.append(f"events[{index}].{field} is required")
        if not isinstance(event.get("data_labels"), list):
            errors.append(f"events[{index}].data_labels must be a list")
        if event.get("source_system") not in {"github", "mcp", "ci", "agent", "unknown"}:
            errors.append(f"events[{index}].source_system is unknown")
    privacy = check_telemetry(document, build_policy("source-free"))
    if not privacy["valid"]:
        errors.append("normalized telemetry contains forbidden private content")
    return errors


def explain_normalized(document: dict[str, object]) -> str:
    events_obj = document.get("events", [])
    events = cast(list[dict[str, object]], events_obj) if isinstance(events_obj, list) else []
    source_counts = Counter(str(event.get("source_system", "unknown")) for event in events)
    risk_counts = Counter(str(event.get("risk_bucket", "unknown")) for event in events)
    return (
        f"Normalized telemetry {document.get('schema_version', 'unknown')} contains "
        f"{len(events)} event(s). Sources: {dict(sorted(source_counts.items()))}. "
        f"Risk buckets: {dict(sorted(risk_counts.items()))}. Public fields are limited to "
        "categories, buckets, labels, hashes, decisions, and timestamps."
    )
