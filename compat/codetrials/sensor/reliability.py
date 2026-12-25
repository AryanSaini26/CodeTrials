"""High-volume load fixtures and reliability checks (Phase 15).

Generates a deterministic synthetic load fixture and runs local reliability checks: deduplication,
idempotent ingest, schema migration, privacy rejection rate, event-store integrity, replay
determinism, export validation, and compaction correctness. Results are honestly labeled
``local_demo`` — this is not a production benchmark.
"""

from __future__ import annotations

import json
from typing import cast

from codetrials.sensor.common import sha
from codetrials.sensor.reasons import (
    AGENT_CATEGORIES,
    EVENT_CATEGORIES,
    RISK_BUCKETS,
    SOURCE_SYSTEMS,
    TOOL_CATEGORIES,
)
from codetrials.sensor.schema import SCHEMA_VERSION

RELIABILITY_CHECKS: tuple[str, ...] = (
    "deduplication",
    "idempotent_ingest",
    "schema_migration",
    "privacy_rejection_rate",
    "event_store_integrity",
    "replay_determinism",
    "export_validation",
    "compaction_correctness",
)


def _synthetic_event(index: int) -> dict[str, object]:
    seed = sha(f"load:{index}")
    sources = [s for s in SOURCE_SYSTEMS if s != "unknown"]
    events = [e for e in EVENT_CATEGORIES if e != "unknown"]
    tools = [t for t in TOOL_CATEGORIES if t != "unknown"]
    agents = [a for a in AGENT_CATEGORIES if a != "unknown"]
    risks = [r for r in RISK_BUCKETS if r != "unknown"]
    return {
        "event_id": f"ctevt_{seed[:12]}",
        "schema_version": SCHEMA_VERSION,
        "trace_id": f"cttrace_{sha('trace:' + seed)[:12]}",
        "session_hash": sha("session:" + seed),
        "source_system": sources[index % len(sources)],
        "event_category": events[index % len(events)],
        "agent_category": agents[index % len(agents)],
        "agent_identity_hash": sha("agent:" + seed),
        "tool_category": tools[index % len(tools)],
        "server_category": ("local", "remote")[index % 2],
        "permission_category": "unknown",
        "credential_scope_category": "read_only",
        "data_labels": ["repo_internal"],
        "decision_category": "unknown",
        "risk_bucket": risks[index % len(risks)],
        "artifact_hash": sha("artifact:" + seed),
        "created_at": "2026-07-08T00:00:00Z",
    }


def generate_load_fixture(count: int) -> str:
    """Generate a deterministic JSONL load fixture of ``count`` canonical events."""
    return "".join(
        json.dumps(_synthetic_event(index), sort_keys=True) + "\n" for index in range(count))


def _events_from_fixture(text: str) -> list[dict[str, object]]:
    events: list[dict[str, object]] = []
    for line in text.splitlines():
        line = line.strip()
        if line:
            parsed = json.loads(line)
            if isinstance(parsed, dict):
                events.append(cast("dict[str, object]", parsed))
    return events


def load_test(text: str) -> dict[str, object]:
    """Run the full pipeline over a load fixture locally and report bucketed results."""
    from codetrials.sensor.event_store import build_store, verify_store
    from codetrials.sensor.export import export_events
    from codetrials.sensor.replay import replay

    events = _events_from_fixture(text)
    store = build_store(events)
    store_valid = bool(verify_store(store)["valid"])
    export_text, _ = export_events(events, "jsonl")
    replay_result = replay(events)
    return {
        "mode": "local_demo",
        "event_count": len(events),
        "throughput_bucket": _throughput_bucket(len(events)),
        "event_store_valid": store_valid,
        "export_bytes_bucket": _bytes_bucket(len(export_text)),
        "replay_status": str(replay_result["replay_status"]),
        "state": "sensor_export_ready" if store_valid else "sensor_event_store_invalid",
    }


def _throughput_bucket(count: int) -> str:
    if count >= 10000:
        return "ten_thousand_plus"
    if count >= 1000:
        return "thousands"
    if count >= 100:
        return "hundreds"
    return "tens"


def _bytes_bucket(size: int) -> str:
    if size >= 1_000_000:
        return "megabytes"
    if size >= 1000:
        return "kilobytes"
    return "bytes"


def reliability_check(*, sample: int = 200) -> dict[str, object]:
    """Run the reliability checks against a deterministic sample."""
    from codetrials.sensor.event_store import build_store, compact_store, verify_store
    from codetrials.sensor.export import validate_export
    from codetrials.sensor.migration import migrate_events
    from codetrials.sensor.privacy import check_privacy
    from codetrials.sensor.replay import replay

    events = _events_from_fixture(generate_load_fixture(sample))
    results: dict[str, bool] = {}

    doubled = events + events
    results["deduplication"] = _store_entry_count(compact_store(build_store(doubled))) == sample
    results["idempotent_ingest"] = build_store(events) == build_store(events)
    migrated = migrate_events(events, "1.0", "1.1")
    migrated_events = cast("list[dict[str, object]]", migrated["events"])
    results["schema_migration"] = all(
        e.get("schema_version") == "1.1" for e in migrated_events)
    leaky = [{"source_system": "mcp", "prompt": "secret"}]
    results["privacy_rejection_rate"] = check_privacy(cast("list[object]", leaky))[
        "rejected_count"] == 1
    results["event_store_integrity"] = bool(verify_store(build_store(events))["valid"])
    results["replay_determinism"] = replay(events)["replay_hash"] == replay(events)["replay_hash"]
    export_text, _ = _safe_export(events)
    results["export_validation"] = validate_export(export_text, "jsonl")
    results["compaction_correctness"] = _store_entry_count(
        compact_store(build_store(events))) == sample

    passed = sum(1 for value in results.values() if value)
    return {
        "mode": "local_demo",
        "sample": sample,
        "checks": {name: results.get(name, False) for name in RELIABILITY_CHECKS},
        "passed": passed,
        "total": len(RELIABILITY_CHECKS),
        "state": "sensor_ready" if passed == len(RELIABILITY_CHECKS) else "sensor_replay_failed",
    }


def _safe_export(events: list[dict[str, object]]) -> tuple[str, dict[str, object]]:
    from codetrials.sensor.export import export_events

    return export_events(events, "jsonl")


def _store_entry_count(store_text: str) -> int:
    return len([line for line in store_text.splitlines() if line.strip()])
