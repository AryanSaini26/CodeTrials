"""Enforce the telemetry field allowlist before anything is sent."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict

from codetrials.telemetry.schema import (
    ALLOWED_EVENTS,
    ALLOWED_FIELDS,
    FORBIDDEN_FIELDS,
    TelemetryEvent,
)


class TelemetryError(ValueError):
    """Raised when a payload would carry disallowed data."""


def assert_no_forbidden(payload: Mapping[str, object]) -> None:
    """Raise if any forbidden field name appears in the payload."""
    present = FORBIDDEN_FIELDS & set(payload)
    if present:
        raise TelemetryError(f"telemetry payload contains forbidden fields: {sorted(present)}")


def sanitize_payload(payload: Mapping[str, object]) -> dict[str, object]:
    """Return a payload with only allowlisted fields; reject forbidden ones."""
    assert_no_forbidden(payload)
    return {key: value for key, value in payload.items() if key in ALLOWED_FIELDS}


def event_payload(event: TelemetryEvent) -> dict[str, object]:
    """Build the safe, sanitized payload for an event."""
    if event.event not in ALLOWED_EVENTS:
        raise TelemetryError(f"unknown telemetry event: {event.event}")
    raw = asdict(event)
    raw["feature_flags"] = list(event.feature_flags)
    return sanitize_payload(raw)
