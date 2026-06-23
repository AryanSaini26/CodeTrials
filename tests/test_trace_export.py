from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any, cast

from codetrials.trace import to_chrome_trace, to_otlp
from codetrials.trace.events import TraceEvent


def _event(
    event_type: str, *, ts: datetime, sequence: int, duration_ms: int | None = None, **data: object
) -> TraceEvent:
    return TraceEvent(
        run_id="run-x",
        suite_run_id="s",
        agent_name="a",
        task_id="t",
        attempt=1,
        type=event_type,  # type: ignore[arg-type]
        timestamp=ts,
        sequence=sequence,
        duration_ms=duration_ms,
        data=cast("dict[str, Any]", data),
    )


def _events() -> tuple[TraceEvent, ...]:
    base = datetime(2026, 1, 1, tzinfo=UTC)
    return (
        _event("session_started", ts=base, sequence=1),
        _event(
            "command_finished",
            ts=base + timedelta(seconds=2),
            sequence=2,
            duration_ms=1500,
            phase="agent",
            exit_code=0,
        ),
        _event("session_finished", ts=base + timedelta(seconds=4), sequence=3, duration_ms=4000),
    )


def test_chrome_trace_has_events_and_durations() -> None:
    chrome = cast(dict[str, Any], to_chrome_trace(_events()))
    trace_events = chrome["traceEvents"]
    assert len(trace_events) == 3
    command = trace_events[1]
    assert command["ph"] == "X"
    assert command["dur"] == 1_500_000  # microseconds
    assert command["args"]["exit_code"] == 0
    # First event is instantaneous.
    assert trace_events[0]["ph"] == "i"


def test_chrome_trace_empty() -> None:
    chrome = cast(dict[str, Any], to_chrome_trace(()))
    assert chrome["traceEvents"] == []


def test_otlp_export_structure() -> None:
    otlp = cast(dict[str, Any], to_otlp(_events()))
    spans = otlp["resourceSpans"][0]["scopeSpans"][0]["spans"]
    assert len(spans) == 3
    span = spans[1]
    assert span["name"] == "command_finished"
    # 1500 ms duration -> end is 1.5e9 ns after start.
    assert int(span["endTimeUnixNano"]) - int(span["startTimeUnixNano"]) == 1_500_000_000
    # All spans share one trace id.
    assert len({s["traceId"] for s in spans}) == 1
    assert all(len(s["spanId"]) == 16 for s in spans)


def test_otlp_attributes_are_redacted_metadata_only() -> None:
    otlp = cast(dict[str, Any], to_otlp(_events()))
    span = otlp["resourceSpans"][0]["scopeSpans"][0]["spans"][1]
    keys = {attr["key"] for attr in span["attributes"]}
    assert "data.exit_code" in keys
    assert "codetrials.run_id" in keys
