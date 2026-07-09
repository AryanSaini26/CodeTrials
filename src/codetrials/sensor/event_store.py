"""Privacy-preserving event store with hash-chain integrity (Phase 10).

Stores canonical traces as JSONL where each record is chained to the previous by a hash, so any
tampering with a stored event breaks verification. Summaries are bucket-only. Compaction dedupes
by event id. No raw private data is ever stored — the store holds canonical events only.
"""

from __future__ import annotations

import json
from typing import cast

from codetrials.sensor.common import canonical, find_forbidden_keys, sha

STORE_VERSION = "1.0"
_GENESIS = "0" * 64


def _entry_hash(prev_hash: str, event: dict[str, object]) -> str:
    return sha(prev_hash + "|" + canonical(event))


def build_store(events: list[dict[str, object]]) -> str:
    """Build a hash-chained JSONL event store from canonical events."""
    lines: list[str] = []
    prev = _GENESIS
    for seq, event in enumerate(events):
        entry_hash = _entry_hash(prev, event)
        record = {
            "seq": seq,
            "prev_hash": prev,
            "entry_hash": entry_hash,
            "event": event,
        }
        lines.append(json.dumps(record, sort_keys=True))
        prev = entry_hash
    return "\n".join(lines) + ("\n" if lines else "")


def _records(text: str) -> list[dict[str, object]]:
    records: list[dict[str, object]] = []
    for line in text.splitlines():
        line = line.strip()
        if line:
            parsed = json.loads(line)
            if isinstance(parsed, dict):
                records.append(cast("dict[str, object]", parsed))
    return records


def verify_store(text: str) -> dict[str, object]:
    """Verify the hash chain; report the first broken sequence, if any."""
    records = _records(text)
    prev = _GENESIS
    broken_at: int | None = None
    forbidden = 0
    for index, record in enumerate(records):
        event = record.get("event")
        event_dict = cast("dict[str, object]", event) if isinstance(event, dict) else {}
        forbidden += len(find_forbidden_keys(event_dict))
        expected = _entry_hash(prev, event_dict)
        if record.get("prev_hash") != prev or record.get("entry_hash") != expected:
            broken_at = index
            break
        prev = expected
    valid = broken_at is None and forbidden == 0
    return {
        "valid": valid,
        "entry_count": len(records),
        "broken_at": broken_at,
        "forbidden": forbidden,
        "state": "sensor_event_store_valid" if valid else "sensor_event_store_invalid",
        "reason_code": "SENSOR_EVENT_STORE_VALID" if valid else "SENSOR_EVENT_STORE_INVALID",
    }


def summarize_store(text: str) -> dict[str, object]:
    records = _records(text)
    by_source: dict[str, int] = {}
    by_category: dict[str, int] = {}
    by_risk: dict[str, int] = {}
    for record in records:
        event = record.get("event")
        if not isinstance(event, dict):
            continue
        data = cast("dict[str, object]", event)
        by_source[str(data.get("source_system"))] = by_source.get(
            str(data.get("source_system")), 0) + 1
        by_category[str(data.get("event_category"))] = by_category.get(
            str(data.get("event_category")), 0) + 1
        by_risk[str(data.get("risk_bucket"))] = by_risk.get(str(data.get("risk_bucket")), 0) + 1
    return {
        "entry_count": len(records),
        "by_source_system": by_source,
        "by_event_category": by_category,
        "by_risk_bucket": by_risk,
    }


def compact_store(text: str) -> str:
    """Deduplicate by event id (keeping the last occurrence) and rebuild the chain."""
    records = _records(text)
    by_id: dict[str, dict[str, object]] = {}
    order: list[str] = []
    for record in records:
        event = record.get("event")
        if not isinstance(event, dict):
            continue
        data = cast("dict[str, object]", event)
        event_id = str(data.get("event_id", sha(canonical(data))))
        if event_id not in by_id:
            order.append(event_id)
        by_id[event_id] = data
    return build_store([by_id[event_id] for event_id in order])
