"""Privacy-preserving JSONL event store for normalized pilot telemetry."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import cast

from codetrials.pilot.privacy import build_policy, check_telemetry
from codetrials.pilot.telemetry_normalizer import load_normalized, validate_normalized

STORE_SCHEMA_VERSION = "2.7"


def _hash(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _record(index: int, event: dict[str, object], previous_hash: str) -> dict[str, object]:
    event_hash = _hash(event)
    chain_hash = _hash([index, event_hash, previous_hash])
    return {
        "schema_version": STORE_SCHEMA_VERSION,
        "record_index": index,
        "event": event,
        "event_hash": event_hash,
        "previous_hash": previous_hash,
        "chain_hash": chain_hash,
    }


def store_events(source: Path, out: Path) -> dict[str, object]:
    document = load_normalized(source)
    errors = validate_normalized(document)
    if errors:
        raise ValueError("; ".join(errors))
    events = cast(list[dict[str, object]], document["events"])
    previous_hash = ""
    records: list[dict[str, object]] = []
    for index, event in enumerate(events):
        record = _record(index, event, previous_hash)
        records.append(record)
        previous_hash = str(record["chain_hash"])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        "".join(json.dumps(record, sort_keys=True) + "\n" for record in records),
        encoding="utf-8",
    )
    return {
        "schema_version": STORE_SCHEMA_VERSION,
        "record_count": len(records),
        "chain_head": previous_hash,
        "out": str(out),
    }


def _load_records(path: Path) -> list[dict[str, object]]:
    records: list[dict[str, object]] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        payload_obj: object = json.loads(line)
        if not isinstance(payload_obj, dict):
            raise ValueError(f"line {line_number} must be a JSON object")
        records.append(cast(dict[str, object], payload_obj))
    return records


def verify_store(path: Path) -> dict[str, object]:
    records = _load_records(path)
    errors: list[str] = []
    previous_hash = ""
    events: list[dict[str, object]] = []
    for expected_index, record in enumerate(records):
        event_obj = record.get("event")
        if not isinstance(event_obj, dict):
            errors.append(f"record {expected_index}: event must be an object")
            continue
        event = cast(dict[str, object], event_obj)
        expected = _record(expected_index, event, previous_hash)
        for field in ("record_index", "event_hash", "previous_hash", "chain_hash"):
            if record.get(field) != expected[field]:
                errors.append(f"record {expected_index}: {field} mismatch")
        previous_hash = str(record.get("chain_hash", ""))
        events.append(event)
    document: dict[str, object] = {
        "schema_version": "1.0",
        "event_count": len(events),
        "events": events,
    }
    telemetry_errors = validate_normalized(document)
    errors.extend(f"telemetry: {error}" for error in telemetry_errors)
    privacy = check_telemetry(document, build_policy("source-free"))
    if not privacy["valid"]:
        errors.append("privacy: forbidden private content")
    return {
        "schema_version": STORE_SCHEMA_VERSION,
        "valid": not errors,
        "record_count": len(records),
        "chain_head": previous_hash,
        "errors": errors,
    }


def summarize_store(path: Path, out: Path) -> dict[str, object]:
    verification = verify_store(path)
    if not verification["valid"]:
        raise ValueError("; ".join(cast(list[str], verification["errors"])))
    records = _load_records(path)
    events = [cast(dict[str, object], record["event"]) for record in records]
    source_counts = Counter(str(event.get("source_system", "unknown")) for event in events)
    risk_counts = Counter(str(event.get("risk_bucket", "unknown")) for event in events)
    category_counts = Counter(str(event.get("event_category", "unknown")) for event in events)
    summary: dict[str, object] = {
        "schema_version": STORE_SCHEMA_VERSION,
        "record_count": len(events),
        "chain_head": verification["chain_head"],
        "source_counts": dict(sorted(source_counts.items())),
        "risk_counts": dict(sorted(risk_counts.items())),
        "category_counts": dict(sorted(category_counts.items())),
        "privacy": "summary buckets only; no raw event payloads",
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return summary
