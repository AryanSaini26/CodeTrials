"""Anonymous, opt-in product telemetry (no code, prompts, diffs, or secrets)."""

from codetrials.telemetry.client import Sender, TelemetryClient
from codetrials.telemetry.redaction import (
    TelemetryError,
    assert_no_forbidden,
    event_payload,
    sanitize_payload,
)
from codetrials.telemetry.schema import (
    ALLOWED_EVENTS,
    ALLOWED_FIELDS,
    FORBIDDEN_FIELDS,
    TelemetryEvent,
    duration_bucket,
)

__all__ = [
    "ALLOWED_EVENTS",
    "ALLOWED_FIELDS",
    "FORBIDDEN_FIELDS",
    "Sender",
    "TelemetryClient",
    "TelemetryError",
    "TelemetryEvent",
    "assert_no_forbidden",
    "duration_bucket",
    "event_payload",
    "sanitize_payload",
]
