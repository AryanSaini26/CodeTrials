"""Structured, redacted execution traces."""

from codetrials.trace.events import EventType, JsonValue, TraceEvent
from codetrials.trace.export_chrome import to_chrome_trace
from codetrials.trace.export_otlp import to_otlp
from codetrials.trace.integrity import (
    TraceSummary,
    TraceVerification,
    summarize_trace,
    verify_trace,
)
from codetrials.trace.recorder import TraceRecorder
from codetrials.trace.timeline import (
    TimelineEntry,
    TraceParseError,
    build_timeline,
    format_elapsed,
    parse_trace,
)

__all__ = [
    "EventType",
    "JsonValue",
    "TimelineEntry",
    "TraceEvent",
    "TraceParseError",
    "TraceRecorder",
    "TraceSummary",
    "TraceVerification",
    "build_timeline",
    "format_elapsed",
    "parse_trace",
    "summarize_trace",
    "to_chrome_trace",
    "to_otlp",
    "verify_trace",
]
