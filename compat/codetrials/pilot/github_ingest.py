"""Privacy-preserving GitHub webhook fixture ingestion for pilots."""

from __future__ import annotations

import hashlib
import html
import json
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

SUPPORTED_EVENTS: tuple[str, ...] = (
    "pull_request",
    "pull_request_review",
    "issue_comment",
    "check_run",
    "check_suite",
    "workflow_run",
    "push",
    "repository",
    "installation",
    "membership",
)

_AGENT_HINTS = ("bot", "agent", "copilot", "codex", "claude", "cursor", "openhands")


@dataclass(frozen=True, slots=True)
class GitHubWebhookRecord:
    schema_version: str
    event: str
    action: str
    delivery_bucket: str
    actor_bucket: str
    repo_bucket: str
    agent_like: bool
    source_fixture: str
    occurred_at: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _bucket(value: object) -> str:
    text = json.dumps(value, sort_keys=True, default=str)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _category(value: object) -> str:
    text = str(value).lower()
    if any(hint in text for hint in _AGENT_HINTS):
        return "agent"
    if "bot" in text:
        return "bot"
    if text:
        return "human"
    return "unknown"


def _load_fixture(path: Path) -> dict[str, object]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("GitHub webhook fixture must be a JSON object")
    return cast("dict[str, object]", payload)


def event_record_from_fixture(path: Path) -> GitHubWebhookRecord:
    fixture = _load_fixture(path)
    event = fixture.get("event")
    if event not in SUPPORTED_EVENTS:
        raise ValueError("unsupported GitHub webhook event")
    event_name = str(event)
    action = fixture.get("action")
    delivery = fixture.get("delivery_id", path.stem)
    payload = fixture.get("payload", {})
    if not isinstance(payload, dict):
        raise ValueError("fixture payload must be a JSON object")
    payload_map = cast("dict[str, object]", payload)
    sender = payload_map.get("sender", {})
    repository = payload_map.get("repository", {})
    actor_bucket = _category(sender)
    agent_like = actor_bucket == "agent" or _category(payload_map) == "agent"
    return GitHubWebhookRecord(
        schema_version="2.7",
        event=event_name,
        action=str(action) if isinstance(action, str) else "unknown",
        delivery_bucket=_bucket(delivery),
        actor_bucket=actor_bucket,
        repo_bucket=_bucket(repository),
        agent_like=agent_like,
        source_fixture=str(path),
        occurred_at=_now(),
    )


def ingest_webhook_fixture(fixture: Path, out: Path) -> dict[str, object]:
    record = event_record_from_fixture(fixture)
    store: dict[str, object] = (
        load_event_store(out) if out.exists() else {"schema_version": "2.7", "events": []}
    )
    raw_events = store.get("events", [])
    if not isinstance(raw_events, list):
        raise ValueError("GitHub webhook event store must contain an events list")
    events = cast("list[dict[str, object]]", raw_events)
    events.append(record.to_dict())
    store["events"] = events
    store["event_count"] = len(events)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(store, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return store


def load_event_store(path: Path) -> dict[str, object]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("GitHub webhook event store must be a JSON object")
    document = cast("dict[str, object]", payload)
    events = document.get("events")
    if not isinstance(events, list):
        raise ValueError("GitHub webhook event store must contain an events list")
    return document


def normalize_events(path: Path, out: Path) -> dict[str, object]:
    store = load_event_store(path)
    events = cast("list[dict[str, object]]", store["events"])
    counts = Counter(str(event.get("event", "unknown")) for event in events)
    agent_like_count = sum(1 for event in events if event.get("agent_like") is True)
    event_counts: dict[str, int] = dict(sorted(counts.items()))
    normalized: dict[str, object] = {
        "schema_version": "2.7",
        "source": str(path),
        "event_count": len(events),
        "agent_like_count": agent_like_count,
        "event_counts": event_counts,
        "events": events,
        "privacy": "source-free; raw PR, issue, comment, path, name, and email fields omitted",
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(normalized, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return normalized


def render_report(normalized_path: Path, out: Path) -> str:
    payload = json.loads(normalized_path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("normalized GitHub telemetry must be a JSON object")
    document = cast("dict[str, object]", payload)
    counts = cast("dict[str, object]", document.get("event_counts", {}))
    rows = "\n".join(
        f"<tr><td>{html.escape(event)}</td><td>{html.escape(str(count))}</td></tr>"
        for event, count in sorted(counts.items())
    )
    body = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>Pilot GitHub Events</title></head>
<body>
<h1>Production Pilot GitHub Events</h1>
<p>Source-free report. Raw PR, issue, comment, path, name, and email fields are omitted.</p>
<p>Events: {html.escape(str(document.get("event_count", 0)))} · Agent-like:
{html.escape(str(document.get("agent_like_count", 0)))}</p>
<table><thead><tr><th>Event</th><th>Count</th></tr></thead><tbody>{rows}</tbody></table>
</body></html>
"""
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(body, encoding="utf-8")
    return body
