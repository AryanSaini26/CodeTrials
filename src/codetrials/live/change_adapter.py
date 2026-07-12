"""Adapter from normalized live GitHub events to v3.3 Agentic Change Records."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.change.common import find_forbidden_keys, hash_obj
from codetrials.change.record import ingest_fixture, validate_record
from codetrials.risk import scan_and_redact


def load_normalized_event(path: Path) -> dict[str, object]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{path}: invalid JSON: {error}") from error
    if not isinstance(value, dict):
        raise ValueError(f"{path}: normalized event must be a JSON object")
    return cast("dict[str, object]", value)


def change_record_from_event(event: dict[str, object]) -> dict[str, object]:
    """Map a normalized live event into the existing v3.3 source-free change record."""
    _validate_event(event)
    fixture = {
        "change_id": str(event["delivery_hash"]),
        "pr": str(event.get("pr_hash", event["delivery_hash"])),
        "change_type": _change_type(event),
        "agent_category": _agent_category(event),
        "session": str(event["delivery_hash"]),
        "source_system": "github",
        "author": _author_category(event),
        "change_size": _change_size(event),
        "touched_surface": _touched_surface(event),
        "ci_status": _ci_status(event),
        "review_status": _review_status(event),
        "sensitive_area": "unknown",
        "label": str(event.get("label", "pilot_candidate")),
    }
    record = ingest_fixture(fixture)
    record["source_event_hash"] = hash_obj(event)
    record["live_reason_codes"] = list(cast("list[object]", event.get("reason_codes", [])))
    record["reason_codes"] = ["CHANGE_RECORD_INGESTED", "LIVE_ASSURANCE_RUN_READY"]
    _assert_source_free(record)
    validation = validate_record(record)
    if not validation["valid"]:
        raise ValueError(f"generated change record is invalid: {validation}")
    return record


def write_change_record(path: Path, record: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _validate_event(event: dict[str, object]) -> None:
    required = ("delivery_hash", "event_category", "action_category", "reason_codes")
    missing = [field for field in required if field not in event]
    if missing:
        raise ValueError(f"normalized event missing required fields: {', '.join(missing)}")
    if event.get("event_category") == "unknown":
        raise ValueError("unknown live event cannot be converted into a change record")
    _assert_source_free(event)


def _assert_source_free(payload: dict[str, object]) -> None:
    forbidden = find_forbidden_keys(payload)
    if forbidden:
        raise ValueError(f"forbidden private fields: {', '.join(sorted(forbidden))}")
    text = json.dumps(payload, sort_keys=True)
    redacted = scan_and_redact(text, "live-change-record.json")
    if redacted.matches:
        raise ValueError("secret-like values are not allowed in live change records")


def _change_type(event: dict[str, object]) -> str:
    category = str(event.get("event_category", "unknown"))
    action = str(event.get("action_category", "unknown"))
    if category in {"check_run", "check_suite", "workflow_run"}:
        return "ci_change"
    if category == "push":
        return "unknown"
    if category == "pull_request" and action in {"synchronize", "opened", "reopened"}:
        return "unknown"
    return "unknown"


def _agent_category(event: dict[str, object]) -> str:
    category = str(event.get("agent_category", "unknown"))
    return category if category in {
        "claude_code",
        "codex",
        "cursor",
        "copilot",
        "devin",
        "openhands",
        "internal",
        "custom",
    } else "unknown"


def _author_category(event: dict[str, object]) -> str:
    if str(event.get("agent_signal_bucket")) in {"agent_authored", "bot_signal"}:
        return "agent"
    if event.get("sender_category") == "human":
        return "human"
    return "unknown"


def _change_size(event: dict[str, object]) -> str:
    surface = str(event.get("changed_surface_bucket", "unknown"))
    return {
        "small": "small",
        "medium": "medium",
        "large": "large",
    }.get(surface, "unknown")


def _touched_surface(event: dict[str, object]) -> str:
    surface = str(event.get("changed_surface_bucket", "unknown"))
    return {
        "small": "narrow",
        "medium": "moderate",
        "large": "broad",
    }.get(surface, "unknown")


def _ci_status(event: dict[str, object]) -> str:
    status = str(event.get("ci_status_bucket", "unknown"))
    return status if status in {"passed", "failed", "pending", "unknown"} else "unknown"


def _review_status(event: dict[str, object]) -> str:
    status = str(event.get("review_status_bucket", "unknown"))
    return (
        status
        if status in {"approved", "changes_requested", "pending", "unknown"}
        else "unknown"
    )
