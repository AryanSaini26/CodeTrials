"""Telemetry normalizer (Phase 9).

Merges GitHub, MCP, CI, local-agent, Gateway, ADR, and Trust events into one stream of canonical
source-free traces. Projects every event onto the canonical schema fields (dropping source-specific
extras), generates deterministic trace/session hashes, preserves source system / event category /
data labels, and runs the privacy check before emitting output.
"""

from __future__ import annotations

import json
from typing import cast

from codetrials.sensor.common import make_id, sha
from codetrials.sensor.reasons import EVENT_CATEGORIES, SOURCE_SYSTEMS
from codetrials.sensor.schema import REQUIRED_FIELDS

SCHEMA_VERSION = "1.0"

_DEFAULTS: dict[str, object] = {
    "schema_version": SCHEMA_VERSION,
    "source_system": "unknown",
    "event_category": "unknown",
    "agent_category": "unknown",
    "tool_category": "unknown",
    "server_category": "unknown",
    "permission_category": "unknown",
    "credential_scope_category": "unknown",
    "decision_category": "unknown",
    "risk_bucket": "unknown",
    "created_at": "",
}


def project_canonical(event: object) -> dict[str, object]:
    """Project an event (from any source) onto the canonical schema fields."""
    data = cast("dict[str, object]", event) if isinstance(event, dict) else {}
    identity = sha(json.dumps(data, sort_keys=True, default=str))
    projected: dict[str, object] = {}
    for field in REQUIRED_FIELDS:
        if field in data:
            projected[field] = data[field]
        elif field == "event_id":
            projected[field] = make_id("ctevt", identity)
        elif field == "trace_id":
            projected[field] = data.get("trace_id", make_id("cttrace", sha("trace:" + identity)))
        elif field in ("session_hash", "agent_identity_hash", "artifact_hash"):
            projected[field] = data.get(field, sha(field + ":" + identity))
        elif field == "data_labels":
            labels = data.get("data_labels")
            projected[field] = (
                [str(x) for x in cast("list[object]", labels)]
                if isinstance(labels, list) else ["unknown"])
        else:
            projected[field] = _DEFAULTS.get(field, "unknown")
    # Conservative handling of unknown enum values.
    if projected["source_system"] not in SOURCE_SYSTEMS:
        projected["source_system"] = "unknown"
    if projected["event_category"] not in EVENT_CATEGORIES:
        projected["event_category"] = "unknown"
    return projected


def _events_from(payload: object) -> list[object]:
    if isinstance(payload, dict) and "events" in payload:
        raw = cast("dict[str, object]", payload).get("events")
        return list(cast("list[object]", raw)) if isinstance(raw, list) else []
    if isinstance(payload, list):
        return list(cast("list[object]", payload))
    return [payload]


def normalize(sources: dict[str, object], *, policy_text: str | None = None) -> dict[str, object]:
    """Normalize a mapping of ``source_name -> ingest payload`` into canonical traces."""
    from codetrials.sensor.privacy import check_privacy

    raw_events: list[object] = []
    for payload in sources.values():
        raw_events.extend(_events_from(payload))

    # Privacy is enforced on the *original* event, so forbidden content is rejected honestly
    # rather than silently stripped by canonical projection.
    privacy = check_privacy(raw_events, policy_text)
    rejected_indices: set[int] = set()
    for entry in cast("list[dict[str, object]]", privacy["rejected"]):
        value = entry.get("index")
        if isinstance(value, int):
            rejected_indices.add(value)
    kept = [
        project_canonical(event) for index, event in enumerate(raw_events)
        if index not in rejected_indices
    ]
    return {
        "schema_version": SCHEMA_VERSION,
        "event_count": len(kept),
        "rejected_count": privacy["rejected_count"],
        "events": kept,
        "state": "sensor_event_normalized",
    }


def normalize_from(payload: object, source: str, *, policy_text: str | None = None,
                   ) -> dict[str, object]:
    return normalize({source: payload}, policy_text=policy_text)


def to_jsonl(result: dict[str, object]) -> str:
    events = cast("list[dict[str, object]]", result.get("events", []))
    return "".join(json.dumps(event, sort_keys=True) + "\n" for event in events)


def from_jsonl(text: str) -> list[dict[str, object]]:
    events: list[dict[str, object]] = []
    for line in text.splitlines():
        line = line.strip()
        if line:
            parsed = json.loads(line)
            if isinstance(parsed, dict):
                events.append(cast("dict[str, object]", parsed))
    return events


def explain(result: object) -> str:
    if not isinstance(result, dict):
        return "Normalization: unknown."
    data = cast("dict[str, object]", result)
    events = cast("list[dict[str, object]]", data.get("events", []))
    sources: dict[str, int] = {}
    for event in events:
        sources[str(event.get("source_system"))] = sources.get(
            str(event.get("source_system")), 0) + 1
    breakdown = ", ".join(f"{src}:{count}" for src, count in sorted(sources.items()))
    return (
        f"Normalized {data.get('event_count', 0)} canonical trace(s) "
        f"({data.get('rejected_count', 0)} privacy-rejected). Sources: {breakdown or 'none'}. "
        "Every event carries only categories, buckets, hashes, labels, and a timestamp."
    )
