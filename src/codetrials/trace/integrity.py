"""Trace summarization and tamper-evident integrity verification.

Every attempt's ``trace.jsonl`` is registered in the run's ``manifest.json`` with
a SHA-256 of its bytes at the moment the run finished. Verification recomputes
that hash and confirms the file still parses as an ordered event stream, so
post-hoc edits to a trace are detectable.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.trace.timeline import TraceParseError, parse_trace


@dataclass(frozen=True, slots=True)
class TraceSummary:
    path: str
    event_count: int
    first_event_at: str | None
    last_event_at: str | None
    sha256: str


@dataclass(frozen=True, slots=True)
class TraceVerification:
    ok: bool
    reason: str
    event_count: int
    computed_sha256: str
    expected_sha256: str | None


def summarize_trace(trace_path: Path) -> TraceSummary:
    """Hash and describe a trace file without trusting any stored metadata."""
    events = parse_trace(trace_path)
    digest = _sha256(trace_path)
    return TraceSummary(
        path=str(trace_path),
        event_count=len(events),
        first_event_at=events[0].timestamp.isoformat() if events else None,
        last_event_at=events[-1].timestamp.isoformat() if events else None,
        sha256=digest,
    )


def verify_trace(run_dir: Path) -> TraceVerification:
    """Verify a run's trace against the hash recorded in its manifest."""
    trace_path = run_dir / "trace.jsonl"
    if not trace_path.is_file():
        return TraceVerification(False, "no trace.jsonl in run directory", 0, "", None)
    try:
        events = parse_trace(trace_path)
    except TraceParseError as error:
        return TraceVerification(False, f"trace does not parse: {error}", 0, "", None)
    computed = _sha256(trace_path)
    expected = _manifest_sha256(run_dir / "manifest.json")
    if expected is None:
        return TraceVerification(
            False,
            "no recorded trace hash in manifest.json (run may predate integrity checks)",
            len(events),
            computed,
            None,
        )
    if computed != expected:
        return TraceVerification(
            False,
            "trace hash does not match manifest; the trace may have been modified",
            len(events),
            computed,
            expected,
        )
    return TraceVerification(True, "trace is intact", len(events), computed, expected)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def _manifest_sha256(manifest_path: Path) -> str | None:
    if not manifest_path.is_file():
        return None
    try:
        payload = cast(object, json.loads(manifest_path.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(payload, dict):
        return None
    artifacts = cast("dict[str, object]", payload).get("artifacts", [])
    if not isinstance(artifacts, list):
        return None
    for record in cast("list[object]", artifacts):
        if not isinstance(record, dict):
            continue
        entry = cast("dict[str, object]", record)
        if entry.get("relative_path") == "trace.jsonl":
            value = entry.get("sha256")
            return str(value) if value is not None else None
    return None
