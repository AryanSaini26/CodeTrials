"""Normalize ingested work into a vendor-independent activity timeline."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import cast

from codetrials.ingest.models import AgentActivityEvent, AgentWorkItem
from codetrials.ingest.store import IngestStore
from codetrials.pr.changed_files import changed_files_from_diff

# Map common native/vendor trace event names to normalized types.
_TYPE_MAP: dict[str, str] = {
    "session_started": "user_request",
    "command_started": "command_started",
    "command_finished": "command_finished",
    "diff_captured": "file_written",
    "changed_file": "file_written",
    "finding": "policy_warning",
    "error": "error",
    "user_request": "user_request",
    "agent_message": "agent_message",
    "tool_call": "tool_call",
    "pr_created": "pr_created",
}


def normalize_activity(
    store: IngestStore, work_item: AgentWorkItem
) -> tuple[AgentActivityEvent, ...]:
    """Build a normalized activity timeline for a work item from its artifacts."""
    directory = store.work_dir(work_item.id)
    events: list[AgentActivityEvent] = []

    if work_item.prompt_summary:
        events.append(
            _event(
                work_item, "user_request", message=work_item.prompt_summary, origin="reported"
            )
        )

    trace_path = directory / "trace.jsonl"
    if trace_path.is_file():
        events.extend(_from_trace(work_item, trace_path))

    diff_path = directory / "diff.patch"
    if diff_path.is_file():
        diff_text = diff_path.read_text(encoding="utf-8", errors="replace")
        for path in changed_files_from_diff(diff_text):
            # Diff-derived changes are facts CodeTrials observed directly.
            events.append(
                _event(work_item, "file_written", file_path=path, origin="observed")
            )

    normalized = directory / "normalized.json"
    normalized.write_text(
        json.dumps([_event_to_dict(event) for event in events], indent=2),
        encoding="utf-8",
    )
    return tuple(events)


def _from_trace(work_item: AgentWorkItem, path: Path) -> list[AgentActivityEvent]:
    events: list[AgentActivityEvent] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            raw = json.loads(line)
        except json.JSONDecodeError:
            events.append(_event(work_item, "unknown", message=line[:200]))
            continue
        if not isinstance(raw, dict):
            continue
        record = cast("dict[str, object]", raw)
        raw_type = str(record.get("type") or record.get("event") or "unknown")
        events.append(
            _event(
                work_item,
                _TYPE_MAP.get(raw_type, "unknown"),
                timestamp=_opt_str(record.get("timestamp") or record.get("ts")),
                message=_opt_str(record.get("message") or record.get("text")),
                tool_name=_opt_str(record.get("tool_name") or record.get("tool")),
                file_path=_opt_str(record.get("file_path") or record.get("file")),
                origin="reported",
            )
        )
    return events


def _event(
    work_item: AgentWorkItem,
    event_type: str,
    *,
    timestamp: str | None = None,
    actor: str | None = None,
    message: str | None = None,
    tool_name: str | None = None,
    file_path: str | None = None,
    risk_category: str | None = None,
    origin: str = "observed",
) -> AgentActivityEvent:
    return AgentActivityEvent(
        id=f"evt-{uuid.uuid4().hex[:10]}",
        work_item_id=work_item.id,
        agent_name=work_item.agent_name,
        type=event_type,
        timestamp=timestamp,
        actor=actor,
        message=message,
        tool_name=tool_name,
        file_path=file_path,
        risk_category=risk_category,
        origin=origin,
    )


def _event_to_dict(event: AgentActivityEvent) -> dict[str, object]:
    from dataclasses import asdict

    return asdict(event)


def _opt_str(value: object) -> str | None:
    return None if value is None else str(value)
