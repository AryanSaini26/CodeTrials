"""Source-free agent session fixture ingestion for Production Pilot Runtime."""

from __future__ import annotations

import hashlib
import html
import json
from collections import Counter
from pathlib import Path
from typing import cast

from codetrials.risk import scan_and_redact

AGENT_CATEGORIES = {
    "claude_code",
    "codex",
    "copilot",
    "cursor",
    "devin",
    "openhands",
    "internal",
    "unknown",
}
OUTCOMES = {"success", "failure", "blocked", "cancelled", "unknown"}
MODES = {"autonomous", "assistant", "review", "batch", "unknown"}


def _hash(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _agent_category(value: object) -> str:
    text = str(value).lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "claude": "claude_code",
        "claude_code": "claude_code",
        "claude_code_cli": "claude_code",
        "codex": "codex",
        "openai_codex": "codex",
        "github_copilot": "copilot",
        "copilot": "copilot",
        "cursor": "cursor",
        "devin": "devin",
        "openhands": "openhands",
        "open_hands": "openhands",
        "internal": "internal",
    }
    return aliases.get(text, "unknown")


def _outcome(value: object) -> str:
    text = str(value or "unknown").lower()
    return text if text in OUTCOMES else "unknown"


def _mode(value: object) -> str:
    text = str(value or "unknown").lower()
    return text if text in MODES else "unknown"


def _duration_bucket(value: object) -> str:
    if not isinstance(value, int | float):
        return "unknown"
    if value < 60:
        return "under_1m"
    if value < 300:
        return "1_5m"
    if value < 900:
        return "5_15m"
    return "over_15m"


def _count_bucket(value: object) -> str:
    if not isinstance(value, int):
        return "unknown"
    if value == 0:
        return "none"
    if value <= 3:
        return "small"
    if value <= 10:
        return "medium"
    return "large"


def _extract_agent(raw: dict[str, object]) -> object:
    agent = raw.get("agent", raw.get("agent_category", "unknown"))
    if isinstance(agent, dict):
        agent_map = cast(dict[str, object], agent)
        return (
            agent_map.get("category")
            or agent_map.get("name")
            or agent_map.get("id")
            or "unknown"
        )
    return agent


def _sanitize_session(raw: dict[str, object], source: Path) -> dict[str, object]:
    raw_text = json.dumps(raw, sort_keys=True, default=str)
    if scan_and_redact(raw_text, f"agent-session:{source.name}").matches:
        raise ValueError("agent session fixture contains secret-like raw content")
    file_count = raw.get("file_count")
    if file_count is None and isinstance(raw.get("files"), list):
        file_count = len(cast(list[object], raw["files"]))
    command_count = raw.get("command_count")
    if command_count is None and isinstance(raw.get("terminal_output"), list):
        command_count = len(cast(list[object], raw["terminal_output"]))
    return {
        "schema_version": "2.7",
        "event_type": "agent_session",
        "agent_category": _agent_category(_extract_agent(raw)),
        "outcome": _outcome(raw.get("outcome") or raw.get("status")),
        "mode": _mode(raw.get("mode")),
        "duration_bucket": _duration_bucket(raw.get("duration_seconds")),
        "files_touched_bucket": _count_bucket(file_count),
        "command_count_bucket": _count_bucket(command_count),
        "prompt_hash": _hash(raw.get("prompt", "")) if raw.get("prompt") else "",
        "completion_hash": _hash(raw.get("completion", "")) if raw.get("completion") else "",
        "terminal_output_hash": (
            _hash(raw.get("terminal_output", "")) if raw.get("terminal_output") else ""
        ),
        "source_hash": _hash(source.name),
    }


def _load_json_object(path: Path, label: str) -> dict[str, object]:
    payload_obj: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload_obj, dict):
        raise ValueError(f"{label} must be a JSON object")
    return cast(dict[str, object], payload_obj)


def ingest_fixture(path: Path, out: Path) -> dict[str, object]:
    payload = _load_json_object(path, "agent session fixture")
    raw_sessions_obj = payload.get("sessions", payload.get("events"))
    if not isinstance(raw_sessions_obj, list):
        raise ValueError("agent session fixture requires a sessions list")
    raw_sessions = cast(list[object], raw_sessions_obj)
    events: list[dict[str, object]] = []
    for session in raw_sessions:
        if not isinstance(session, dict):
            raise ValueError("agent session fixture contains malformed sessions")
        events.append(_sanitize_session(cast(dict[str, object], session), path))
    store: dict[str, object] = {
        "schema_version": "2.7",
        "event_count": len(events),
        "events": events,
        "privacy": "source-free; raw prompts, completions, file paths, and terminal output omitted",
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(store, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return store


def load_event_store(path: Path) -> dict[str, object]:
    payload = _load_json_object(path, "agent event store")
    if not isinstance(payload.get("events"), list):
        raise ValueError("agent event store must contain an events list")
    return payload


def normalize_events(path: Path, out: Path) -> dict[str, object]:
    store = load_event_store(path)
    events = cast(list[dict[str, object]], store["events"])
    agent_counts = Counter(str(event.get("agent_category", "unknown")) for event in events)
    outcome_counts = Counter(str(event.get("outcome", "unknown")) for event in events)
    normalized: dict[str, object] = {
        "schema_version": "2.7",
        "event_count": len(events),
        "unknown_agent_count": agent_counts.get("unknown", 0),
        "agent_counts": dict(sorted(agent_counts.items())),
        "outcome_counts": dict(sorted(outcome_counts.items())),
        "events": events,
        "privacy": "source-free; raw prompts, completions, file paths, and terminal output omitted",
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(normalized, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return normalized


def render_report(normalized_path: Path, out: Path) -> str:
    document = _load_json_object(normalized_path, "normalized agent telemetry")
    agent_counts = cast(dict[str, object], document.get("agent_counts", {}))
    outcome_counts = cast(dict[str, object], document.get("outcome_counts", {}))
    agent_rows = "\n".join(
        f"<tr><td>{html.escape(name)}</td><td>{html.escape(str(count))}</td></tr>"
        for name, count in sorted(agent_counts.items())
    )
    outcome_rows = "\n".join(
        f"<tr><td>{html.escape(name)}</td><td>{html.escape(str(count))}</td></tr>"
        for name, count in sorted(outcome_counts.items())
    )
    body = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>Pilot Agent Events</title></head>
<body>
<h1>Production Pilot Agent Sessions</h1>
<p>Source-free report. Raw prompts, completions, file paths, and terminal output are omitted.</p>
<p>Events: {html.escape(str(document.get("event_count", 0)))} · Unknown agents:
{html.escape(str(document.get("unknown_agent_count", 0)))}</p>
<h2>Agent categories</h2>
<table><thead><tr><th>Agent</th><th>Count</th></tr></thead><tbody>{agent_rows}</tbody></table>
<h2>Outcomes</h2>
<table><thead><tr><th>Outcome</th><th>Count</th></tr></thead><tbody>{outcome_rows}</tbody></table>
</body></html>
"""
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(body, encoding="utf-8")
    return body
