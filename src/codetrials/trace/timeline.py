"""Trace JSONL parsing shared by CLI, dashboard, and exports."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from pydantic import ValidationError

from codetrials.trace.events import TraceEvent


class TraceParseError(ValueError):
    """Raised when a trace is unavailable or structurally invalid."""


@dataclass(frozen=True, slots=True)
class TimelineEntry:
    """Presentation-neutral projection of one ordered trace event."""

    elapsed_ms: int
    event: TraceEvent
    summary: str
    artifact_paths: tuple[str, ...] = ()


def parse_trace(path: Path) -> tuple[TraceEvent, ...]:
    if not path.is_file():
        raise TraceParseError(f"trace unavailable: {path}")
    events: list[TraceEvent] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                events.append(TraceEvent.model_validate_json(line))
            except ValidationError as error:
                raise TraceParseError(
                    f"invalid trace event at {path}:{line_number}: {error.errors()[0]['msg']}"
                ) from error
    events.sort(key=lambda event: event.sequence)
    if len({event.sequence for event in events}) != len(events):
        raise TraceParseError(f"trace contains duplicate sequence numbers: {path}")
    return tuple(events)


def build_timeline(events: tuple[TraceEvent, ...]) -> tuple[TimelineEntry, ...]:
    if not events:
        return ()
    started = events[0].timestamp
    return tuple(
        TimelineEntry(
            elapsed_ms=max(0, round((event.timestamp - started).total_seconds() * 1000)),
            event=event,
            summary=_summary(event),
            artifact_paths=_artifact_paths(event),
        )
        for event in events
    )


def format_elapsed(milliseconds: int) -> str:
    minutes, remainder = divmod(milliseconds, 60_000)
    seconds, millis = divmod(remainder, 1_000)
    return f"{minutes:02d}:{seconds:02d}.{millis:03d}"


def _summary(event: TraceEvent) -> str:
    data = event.data
    if event.type == "session_started":
        return f"{event.agent_name} / {event.task_id} / attempt {event.attempt}"
    if event.type == "worktree_snapshot":
        return f"HEAD {_short(data.get('base_commit'))}"
    if event.type == "command_started":
        return f"{_text(data.get('phase'))}: {_command(data.get('command'))}"
    if event.type == "command_finished":
        outcome = "passed" if data.get("succeeded") is True else "failed"
        return (
            f"{_text(data.get('phase'))}: {outcome}, exit {_text(data.get('exit_code'))}, "
            f"{event.duration_ms or 0} ms"
        )
    if event.type == "diff_captured":
        return (
            f"{_text(data.get('files_changed'))} files, "
            f"+{_text(data.get('lines_added'))} / -{_text(data.get('lines_deleted'))}"
        )
    if event.type == "changed_file":
        return f"{_text(data.get('change_type'))}: {_text(data.get('path'))}"
    if event.type == "finding":
        blocking = " [blocking]" if data.get("blocking") is True else ""
        return f"{_text(data.get('category'))}: {event.message or ''}{blocking}"
    if event.type == "secret_detected":
        return event.message or "Secret-like value detected and redacted."
    if event.type == "score_calculated":
        return f"{_text(data.get('final_score'))} ({_text(data.get('grade'))})"
    if event.type == "artifact_registered":
        return f"{_text(data.get('kind'))}: {_text(data.get('path'))}"
    if event.type in {"error", "session_finished"}:
        return event.message or event.type.replace("_", " ")
    return event.message or event.type.replace("_", " ")


def _artifact_paths(event: TraceEvent) -> tuple[str, ...]:
    keys: tuple[str, ...]
    if event.type == "command_finished":
        keys = ("stdout_path", "stderr_path", "metadata_path")
    elif event.type == "diff_captured":
        keys = ("patch_path", "summary_path")
    elif event.type == "artifact_registered":
        keys = ("path",)
    else:
        keys = ()
    return tuple(
        value for key in keys if isinstance((value := event.data.get(key)), str)
    )


def _command(value: object) -> str:
    if isinstance(value, list):
        return " ".join(_text(item) for item in cast(list[object], value))
    return _text(value)


def _text(value: object) -> str:
    if value is None:
        return "—"
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False)


def _short(value: object) -> str:
    return _text(value)[:12]
