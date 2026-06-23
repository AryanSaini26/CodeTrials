"""Trace JSONL parsing shared by CLI, dashboard, and exports."""

from __future__ import annotations

from pathlib import Path

from pydantic import ValidationError

from codetrials.trace.events import TraceEvent


class TraceParseError(ValueError):
    """Raised when a trace is unavailable or structurally invalid."""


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
