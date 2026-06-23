"""Append-only trace recording with recursive secret redaction."""

from __future__ import annotations

import os
from collections.abc import Mapping, Sequence
from datetime import date, datetime
from enum import Enum
from pathlib import Path
from typing import Self, cast

from codetrials.risk import scan_and_redact
from codetrials.trace.events import EventType, JsonValue, Severity, TraceEvent


class TraceRecorder:
    """Write ordered trace events to an attempt-local JSONL file."""

    def __init__(
        self,
        path: Path,
        *,
        run_id: str,
        suite_run_id: str,
        agent_name: str,
        task_id: str,
        attempt: int,
    ) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self._run_id = _redact_string(run_id, "trace.run_id")
        self._suite_run_id = _redact_string(suite_run_id, "trace.suite_run_id")
        self._agent_name = _redact_string(agent_name, "trace.agent_name")
        self._task_id = _redact_string(task_id, "trace.task_id")
        self._attempt = attempt
        self._sequence = 0
        self._handle = path.open("a", encoding="utf-8")

    def emit(
        self,
        event_type: EventType,
        *,
        duration_ms: int | None = None,
        severity: Severity = "info",
        message: str | None = None,
        data: Mapping[str, object] | None = None,
    ) -> TraceEvent:
        if self._handle.closed:
            raise RuntimeError("cannot emit to a closed trace recorder")
        self._sequence += 1
        safe_message = _redact_string(message, "trace.message") if message is not None else None
        safe_data = {
            str(key): _json_safe(value, source=f"trace.data.{key}")
            for key, value in (data or {}).items()
        }
        event = TraceEvent(
            run_id=self._run_id,
            suite_run_id=self._suite_run_id,
            agent_name=self._agent_name,
            task_id=self._task_id,
            attempt=self._attempt,
            type=event_type,
            sequence=self._sequence,
            duration_ms=duration_ms,
            severity=severity,
            message=safe_message,
            data=safe_data,
        )
        self._handle.write(event.model_dump_json() + "\n")
        self._handle.flush()
        os.fsync(self._handle.fileno())
        return event

    def close(self) -> None:
        if not self._handle.closed:
            self._handle.flush()
            os.fsync(self._handle.fileno())
            self._handle.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()


def _json_safe(value: object, *, source: str) -> JsonValue:
    if value is None or isinstance(value, bool | int | float):
        return value
    if isinstance(value, str):
        return _redact_string(value, source)
    if isinstance(value, Path):
        return _redact_string(value.as_posix(), source)
    if isinstance(value, datetime | date):
        return value.isoformat()
    if isinstance(value, Enum):
        return _json_safe(value.value, source=source)
    if isinstance(value, Mapping):
        mapping = cast(Mapping[object, object], value)
        return {
            str(key): _json_safe(item, source=f"{source}.{key}")
            for key, item in mapping.items()
        }
    if isinstance(value, Sequence) and not isinstance(value, bytes | bytearray):
        sequence = cast(Sequence[object], value)
        return [_json_safe(item, source=f"{source}[]") for item in sequence]
    raise TypeError(f"trace data is not JSON-safe: {type(value).__name__}")


def _redact_string(value: str, source: str) -> str:
    return scan_and_redact(value, source).text
