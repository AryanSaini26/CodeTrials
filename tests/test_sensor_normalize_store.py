# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 7: telemetry normalizer + event store integrity."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.sensor import ci, github, local_agent, mcp
from codetrials.sensor.common import find_forbidden_keys
from codetrials.sensor.event_store import (
    build_store,
    compact_store,
    summarize_store,
    verify_store,
)
from codetrials.sensor.normalize import (
    from_jsonl,
    normalize,
    normalize_from,
    project_canonical,
    to_jsonl,
)
from codetrials.sensor.schema import validate_event

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "sensor"


def _all_sources() -> dict[str, object]:
    gh = github.ingest_fixture(json.loads((_FIX / "github/agent-pr-opened.json").read_text()))
    mc = mcp.ingest_fixture(json.loads((_FIX / "mcp/tool-call-stream.json").read_text()))
    ci_ = ci.ingest_fixture(json.loads((_FIX / "ci/github-actions-runs.json").read_text()))
    la = local_agent.capture(agent="claude_code", command="pytest", mode="fixture")
    return {"github": gh, "mcp": mc, "ci": ci_, "local_agent": la}


def test_multi_source_normalization_is_strictly_canonical() -> None:
    result = normalize(_all_sources())
    assert result["event_count"] == 10
    assert result["state"] == "sensor_event_normalized"
    for event in result["events"]:
        check = validate_event(event)
        assert check["valid"] and not check["unknown"], event
    assert find_forbidden_keys(result) == []


def test_per_source_normalization() -> None:
    gh = github.ingest_fixture(json.loads((_FIX / "github/agent-pr-opened.json").read_text()))
    result = normalize_from(gh, "github")
    assert all(e["source_system"] == "github" for e in result["events"])


def test_trace_ids_are_deterministic() -> None:
    a = normalize(_all_sources())
    b = normalize(_all_sources())
    assert [e["trace_id"] for e in a["events"]] == [e["trace_id"] for e in b["events"]]


def test_gateway_adr_trust_unknown_events_normalize() -> None:
    events = [
        {"source_system": "gateway", "event_category": "gateway_decision"},
        {"source_system": "adr", "event_category": "adr_detection"},
        {"source_system": "trust", "event_category": "trust_evidence"},
        {"source_system": "martian", "event_category": "wat"},
    ]
    result = normalize({"mixed": {"events": events}})
    systems = [e["source_system"] for e in result["events"]]
    assert systems == ["gateway", "adr", "trust", "unknown"]
    assert result["events"][3]["event_category"] == "unknown"


def test_privacy_rejects_before_output() -> None:
    result = normalize({"bad": {"events": [{"source_system": "mcp", "prompt": "leak"}]}})
    assert result["event_count"] == 0
    assert result["rejected_count"] == 1


def test_project_canonical_fills_defaults() -> None:
    projected = project_canonical({"source_system": "ci"})
    assert projected["risk_bucket"] == "unknown"
    assert projected["data_labels"] == ["unknown"]
    assert projected["event_id"].startswith("ctevt")


def test_store_roundtrip_and_tamper_detection() -> None:
    events = normalize(_all_sources())["events"]
    store = build_store(events)
    result = verify_store(store)
    assert result["valid"] is True
    assert result["entry_count"] == 10

    lines = store.strip().split("\n")
    record = json.loads(lines[2])
    record["event"]["risk_bucket"] = "critical"
    lines[2] = json.dumps(record, sort_keys=True)
    tampered = "\n".join(lines) + "\n"
    broken = verify_store(tampered)
    assert broken["valid"] is False
    assert broken["broken_at"] == 2


def test_store_missing_and_summary_and_compaction() -> None:
    assert verify_store("")["entry_count"] == 0
    events = normalize(_all_sources())["events"]
    store = build_store(events)
    summary = summarize_store(store)
    assert summary["entry_count"] == 10
    assert summary["by_source_system"]["mcp"] == 3

    doubled = from_jsonl(to_jsonl({"events": events})) * 2
    compacted = compact_store(build_store(doubled))
    assert verify_store(compacted)["entry_count"] == 10
