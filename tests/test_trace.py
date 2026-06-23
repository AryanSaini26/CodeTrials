import json
from datetime import UTC, datetime
from pathlib import Path
from typing import cast
from uuid import UUID

import pytest

from codetrials.trace import (
    TraceEvent,
    TraceParseError,
    TraceRecorder,
    build_timeline,
    format_elapsed,
    parse_trace,
)


def test_trace_event_has_stable_typed_serialization() -> None:
    event = TraceEvent(
        run_id="run-1",
        suite_run_id="suite-1",
        agent_name="good",
        task_id="fix",
        attempt=1,
        type="session_started",
        sequence=1,
    )

    assert UUID(event.event_id).version == 4
    assert event.timestamp.tzinfo == UTC
    assert TraceEvent.model_validate_json(event.model_dump_json()) == event


def test_recorder_appends_flushes_orders_and_recursively_redacts(tmp_path: Path) -> None:
    path = tmp_path / "trace.jsonl"
    secret = "sk-abcdefghijklmnopqrstuvwxyz123456"
    recorder = TraceRecorder(
        path,
        run_id="run-1",
        suite_run_id="suite-1",
        agent_name="good",
        task_id="fix",
        attempt=2,
    )

    first = recorder.emit(
        "session_started",
        message=f"starting with {secret}",
        data={"nested": [{"token": secret}], "path": Path("diff.patch")},
    )
    assert path.read_text(encoding="utf-8").count("\n") == 1
    second = recorder.emit("session_finished", duration_ms=12, data={"passed": True})
    recorder.close()

    raw = path.read_text(encoding="utf-8")
    assert secret not in raw
    assert "[REDACTED:openai_key]" in raw
    assert (first.sequence, second.sequence) == (1, 2)
    assert [event.sequence for event in parse_trace(path)] == [1, 2]

    payload = cast(dict[str, object], json.loads(raw.splitlines()[0]))
    assert payload["attempt"] == 2


def test_parse_trace_sorts_events_and_rejects_duplicates(tmp_path: Path) -> None:
    path = tmp_path / "trace.jsonl"
    later = _finding_event(sequence=2)
    earlier = _finding_event(sequence=1)
    path.write_text(
        later.model_dump_json() + "\n" + earlier.model_dump_json() + "\n",
        encoding="utf-8",
    )

    assert [event.sequence for event in parse_trace(path)] == [1, 2]

    path.write_text(earlier.model_dump_json() + "\n" + earlier.model_dump_json() + "\n")
    with pytest.raises(TraceParseError, match="duplicate sequence"):
        parse_trace(path)


def test_parse_trace_explains_missing_and_invalid_traces(tmp_path: Path) -> None:
    with pytest.raises(TraceParseError, match="trace unavailable"):
        parse_trace(tmp_path / "missing.jsonl")

    invalid = tmp_path / "invalid.jsonl"
    invalid.write_text("{}\n", encoding="utf-8")
    with pytest.raises(TraceParseError, match="invalid trace event"):
        parse_trace(invalid)


def test_builds_presentation_neutral_timeline_entries() -> None:
    started = TraceEvent(
        run_id="run-1",
        suite_run_id="suite-1",
        agent_name="good",
        task_id="fix",
        attempt=1,
        type="session_started",
        sequence=1,
        timestamp=datetime(2026, 6, 23, 12, tzinfo=UTC),
    )
    diff = TraceEvent(
        run_id="run-1",
        suite_run_id="suite-1",
        agent_name="good",
        task_id="fix",
        attempt=1,
        type="diff_captured",
        sequence=2,
        timestamp=datetime(2026, 6, 23, 12, 0, 1, 234_000, tzinfo=UTC),
        data={
            "files_changed": 2,
            "lines_added": 4,
            "lines_deleted": 1,
            "patch_path": "diff.patch",
        },
    )

    timeline = build_timeline((started, diff))

    assert timeline[1].elapsed_ms == 1234
    assert timeline[1].summary == "2 files, +4 / -1"
    assert timeline[1].artifact_paths == ("diff.patch",)
    assert format_elapsed(61_234) == "01:01.234"


def _finding_event(*, sequence: int) -> TraceEvent:
    return TraceEvent(
        run_id="run-1",
        suite_run_id="suite-1",
        agent_name="good",
        task_id="fix",
        attempt=1,
        type="finding",
        sequence=sequence,
    )
