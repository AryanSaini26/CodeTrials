"""Privacy-preserving MCP event ingestion for Production Pilot Runtime."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import cast

from codetrials.risk import scan_and_redact

TOOL_CATEGORIES = {"network", "filesystem", "git", "github", "ci", "database", "unknown"}
SERVER_CATEGORIES = {"local", "remote", "unknown"}
PERMISSION_CATEGORIES = {"network_access", "file_read", "github_pr_create", "unknown"}
INPUT_LABELS = {"public", "repo_internal", "secret_like", "unknown_sensitive"}
OUTPUT_LABELS = {"public", "repo_internal", "unknown_sensitive"}


def _hash(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()


def _sanitize_event(raw: dict[str, object]) -> dict[str, object]:
    if raw.get("event_type") != "mcp_tool_call":
        raise ValueError("unsupported MCP event_type")
    raw_text = json.dumps(raw, sort_keys=True, default=str)
    if scan_and_redact(raw_text, "mcp-event").matches or raw.get("input_label") == "secret_like":
        raise ValueError("MCP event contains secret-like raw content")
    tool_category = str(raw.get("tool_category", "unknown"))
    server_category = str(raw.get("server_category", "unknown"))
    permission_category = str(raw.get("permission_category", "unknown"))
    input_label = str(raw.get("input_label", "unknown_sensitive"))
    output_label = str(raw.get("output_label", "unknown_sensitive"))
    if tool_category not in TOOL_CATEGORIES:
        tool_category = "unknown"
    if server_category not in SERVER_CATEGORIES:
        server_category = "unknown"
    if permission_category not in PERMISSION_CATEGORIES:
        permission_category = "unknown"
    if input_label not in INPUT_LABELS:
        input_label = "unknown_sensitive"
    if output_label not in OUTPUT_LABELS:
        output_label = "unknown_sensitive"
    return {
        "event_type": "mcp_tool_call",
        "tool_category": tool_category,
        "server_category": server_category,
        "permission_category": permission_category,
        "input_label": input_label,
        "output_label": output_label,
        "request_hash": str(raw.get("request_hash") or _hash(raw.get("request", {}))),
        "response_hash": str(raw.get("response_hash") or _hash(raw.get("response", {}))),
    }


def ingest_fixture(path: Path, out: Path) -> dict[str, object]:
    payload_obj: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload_obj, dict):
        raise ValueError("MCP fixture must be a JSON object")
    payload = cast(dict[str, object], payload_obj)
    raw_events_obj = payload.get("events")
    if not isinstance(raw_events_obj, list):
        raise ValueError("MCP fixture requires an events list")
    raw_events = cast(list[object], raw_events_obj)
    events: list[dict[str, object]] = []
    for event in raw_events:
        if not isinstance(event, dict):
            raise ValueError("MCP fixture contains malformed events")
        events.append(_sanitize_event(cast(dict[str, object], event)))
    store: dict[str, object] = {
        "schema_version": "2.7",
        "event_count": len(events),
        "events": events,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(store, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return store


def load_events(path: Path) -> dict[str, object]:
    payload_obj: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload_obj, dict):
        raise ValueError("MCP event store must contain an events list")
    payload = cast(dict[str, object], payload_obj)
    if not isinstance(payload.get("events"), list):
        raise ValueError("MCP event store must contain an events list")
    return payload


def normalize_events(path: Path, out: Path) -> dict[str, object]:
    store = load_events(path)
    events = cast(list[dict[str, object]], store["events"])
    tool_counts = Counter(str(event.get("tool_category", "unknown")) for event in events)
    permission_counts = Counter(
        str(event.get("permission_category", "unknown")) for event in events
    )
    normalized: dict[str, object] = {
        "schema_version": "2.7",
        "event_count": len(events),
        "tool_counts": dict(sorted(tool_counts.items())),
        "permission_counts": dict(sorted(permission_counts.items())),
        "events": events,
        "privacy": "source-free; raw MCP tool inputs and outputs omitted",
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(normalized, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return normalized


def privacy_check(path: Path, out: Path) -> dict[str, object]:
    text = path.read_text(encoding="utf-8")
    result: dict[str, object] = {
        "valid": not scan_and_redact(text, str(path)).matches,
        "raw_inputs_present": "raw_input" in text or '"request"' in text,
        "raw_outputs_present": "raw_output" in text or '"response"' in text,
    }
    result["valid"] = bool(
        result["valid"] and not result["raw_inputs_present"] and not result["raw_outputs_present"]
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result
