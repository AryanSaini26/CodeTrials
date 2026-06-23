"""Export CodeTrials traces to OpenTelemetry OTLP/JSON.

Produces a single resourceSpans document where each CodeTrials event is a span.
Command/verification events carry a real duration; instantaneous events get a
zero-length span. Only redacted metadata is emitted as span attributes.
"""

from __future__ import annotations

import hashlib

from codetrials.trace.events import TraceEvent

_DURATION_EVENTS = {"command_finished", "verification_finished", "session_finished"}


def to_otlp(
    events: tuple[TraceEvent, ...], *, service_name: str = "codetrials"
) -> dict[str, object]:
    """Build an OTLP/JSON document from an ordered trace."""
    spans: list[dict[str, object]] = []
    trace_id = _trace_id(events)
    for event in events:
        start_ns = _unix_nanos(event)
        duration_ns = (
            event.duration_ms * 1_000_000
            if event.duration_ms is not None and event.type in _DURATION_EVENTS
            else 0
        )
        spans.append(
            {
                "traceId": trace_id,
                "spanId": _span_id(event),
                "name": event.type,
                "kind": 1,
                "startTimeUnixNano": str(start_ns),
                "endTimeUnixNano": str(start_ns + duration_ns),
                "attributes": _attributes(event),
            }
        )
    return {
        "resourceSpans": [
            {
                "resource": {
                    "attributes": [_attr("service.name", service_name)],
                },
                "scopeSpans": [
                    {"scope": {"name": "codetrials"}, "spans": spans},
                ],
            }
        ]
    }


def _attributes(event: TraceEvent) -> list[dict[str, object]]:
    attributes = [
        _attr("codetrials.run_id", event.run_id),
        _attr("codetrials.agent", event.agent_name),
        _attr("codetrials.task", event.task_id),
        _attr("codetrials.sequence", event.sequence),
        _attr("codetrials.severity", event.severity),
    ]
    for key, value in event.data.items():
        if isinstance(value, str | int | float | bool):
            attributes.append(_attr(f"data.{key}", value))
    return attributes


def _attr(key: str, value: object) -> dict[str, object]:
    if isinstance(value, bool):
        return {"key": key, "value": {"boolValue": value}}
    if isinstance(value, int):
        return {"key": key, "value": {"intValue": str(value)}}
    if isinstance(value, float):
        return {"key": key, "value": {"doubleValue": value}}
    return {"key": key, "value": {"stringValue": "" if value is None else str(value)}}


def _unix_nanos(event: TraceEvent) -> int:
    return int(event.timestamp.timestamp() * 1_000_000_000)


def _trace_id(events: tuple[TraceEvent, ...]) -> str:
    seed = events[0].run_id if events else "codetrials"
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()[:32]


def _span_id(event: TraceEvent) -> str:
    seed = f"{event.run_id}:{event.sequence}:{event.event_id}"
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()[:16]
