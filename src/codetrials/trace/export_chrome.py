"""Export CodeTrials traces to the Chrome Trace Event format.

The output opens in chrome://tracing and Perfetto. Each trace event becomes a
complete ("X") event with a duration where known, or an instant ("i") event.
Only redacted event metadata is emitted — never stdout/stderr or secrets.
"""

from __future__ import annotations

from codetrials.trace.events import TraceEvent

_DURATION_EVENTS = {"command_finished", "verification_finished", "session_finished"}


def to_chrome_trace(events: tuple[TraceEvent, ...]) -> dict[str, object]:
    """Build a Chrome Trace Event object from an ordered trace."""
    if not events:
        return {"traceEvents": [], "displayTimeUnit": "ms"}
    base = events[0].timestamp
    trace_events: list[dict[str, object]] = []
    for event in events:
        ts_us = int((event.timestamp - base).total_seconds() * 1_000_000)
        entry: dict[str, object] = {
            "name": event.type,
            "cat": event.severity,
            "pid": 1,
            "tid": 1,
            "ts": ts_us,
            "args": {"sequence": event.sequence, **_safe_args(event)},
        }
        if event.duration_ms is not None and event.type in _DURATION_EVENTS:
            entry["ph"] = "X"
            entry["dur"] = int(event.duration_ms * 1000)
        else:
            entry["ph"] = "i"
            entry["s"] = "g"
        trace_events.append(entry)
    return {"traceEvents": trace_events, "displayTimeUnit": "ms"}


def _safe_args(event: TraceEvent) -> dict[str, object]:
    # Trace event data is already redacted by the recorder; pass through scalars.
    return {key: value for key, value in event.data.items() if _is_scalar(value)}


def _is_scalar(value: object) -> bool:
    return isinstance(value, str | int | float | bool) or value is None
