from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.pilot.event_store import store_events, summarize_store, verify_store


def _event(event_id: str, source: str = "mcp", risk: str = "low") -> dict[str, object]:
    return {
        "event_id": event_id,
        "schema_version": "1.0",
        "event_category": "mcp_tool_call" if source == "mcp" else "ci_event",
        "source_system": source,
        "agent_identity_hash": "a" * 64,
        "session_hash": "b" * 64,
        "tool_category": "network" if source == "mcp" else "unknown",
        "permission_category": "network_access" if source == "mcp" else "unknown",
        "data_labels": ["repo_internal"] if source == "mcp" else [],
        "decision_category": "unknown",
        "risk_bucket": risk,
        "artifact_hash": "c" * 64,
        "created_at": "2026-07-08T00:00:00+00:00",
    }


def _normalized(path: Path, events: list[dict[str, object]]) -> None:
    path.write_text(
        json.dumps({"schema_version": "1.0", "event_count": len(events), "events": events}),
        encoding="utf-8",
    )


def test_event_store_writes_verifies_and_summarizes(tmp_path: Path) -> None:
    source = tmp_path / "normalized-telemetry.json"
    store = tmp_path / "pilot-events.jsonl"
    summary_path = tmp_path / "pilot-event-summary.json"
    _normalized(source, [_event("ctpilotevt_1"), _event("ctpilotevt_2", "ci", "medium")])

    result = store_events(source, store)
    verified = verify_store(store)
    summary = summarize_store(store, summary_path)

    assert result["record_count"] == 2
    assert verified["valid"] is True
    assert summary["source_counts"] == {"ci": 1, "mcp": 1}
    assert summary["risk_counts"] == {"low": 1, "medium": 1}
    assert "event_id" not in summary_path.read_text(encoding="utf-8")


def test_event_store_detects_tampering(tmp_path: Path) -> None:
    source = tmp_path / "normalized-telemetry.json"
    store = tmp_path / "pilot-events.jsonl"
    _normalized(source, [_event("ctpilotevt_1")])
    store_events(source, store)
    record = json.loads(store.read_text(encoding="utf-8").splitlines()[0])
    record["event"]["risk_bucket"] = "high"
    store.write_text(json.dumps(record, sort_keys=True) + "\n", encoding="utf-8")

    verified = verify_store(store)

    assert verified["valid"] is False
    assert any("event_hash mismatch" in error for error in cast(list[str], verified["errors"]))


def test_event_store_rejects_private_telemetry(tmp_path: Path) -> None:
    source = tmp_path / "normalized-telemetry.json"
    store = tmp_path / "pilot-events.jsonl"
    private_event = _event("ctpilotevt_1")
    private_event["raw_prompt"] = "Fix src/private/customer.py for jane@example.com"
    _normalized(source, [private_event])

    try:
        store_events(source, store)
    except ValueError as error:
        assert "forbidden private content" in str(error)
    else:  # pragma: no cover - defensive
        raise AssertionError("expected private telemetry to be rejected")


def test_pilot_events_cli_store_verify_summarize(tmp_path: Path) -> None:
    runner = CliRunner()
    source = tmp_path / "normalized-telemetry.json"
    store = tmp_path / "pilot-events.jsonl"
    summary = tmp_path / "pilot-event-summary.json"
    _normalized(source, [_event("ctpilotevt_1")])

    stored = runner.invoke(
        app,
        ["pilot", "events", "store", "--from", str(source), "--out", str(store)],
    )
    assert stored.exit_code == 0, stored.output

    verified = runner.invoke(app, ["pilot", "events", "verify", str(store)])
    assert verified.exit_code == 0, verified.output

    summarized = runner.invoke(
        app,
        ["pilot", "events", "summarize", str(store), "--out", str(summary)],
    )
    assert summarized.exit_code == 0, summarized.output
    assert json.loads(summary.read_text(encoding="utf-8"))["record_count"] == 1
