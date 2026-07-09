"""Unified console state schema (Phase 4).

One schema powers all console pages. Source-free by construction: every field is a category, bucket,
hash, reason code, or timestamp.
"""

from __future__ import annotations

from typing import cast

SCHEMA_VERSION = "1.0"

TOP_LEVEL_FIELDS: tuple[str, ...] = (
    "schema_version",
    "generated_at",
    "setup",
    "sessions",
    "incidents",
    "trust",
    "evidence",
    "reports",
    "recommended_next_actions",
    "privacy",
    "proofs",
)

_OBJECT_FIELDS: tuple[str, ...] = ("setup", "trust", "evidence", "privacy", "proofs")
_LIST_FIELDS: tuple[str, ...] = ("sessions", "incidents", "reports", "recommended_next_actions")

KNOWN_FIELDS: frozenset[str] = frozenset(TOP_LEVEL_FIELDS)


def export_state_schema() -> dict[str, object]:
    """Return the console state schema document (public-safe)."""
    properties: dict[str, object] = {
        "schema_version": {"type": "string", "const": SCHEMA_VERSION},
        "generated_at": {"type": "string", "format": "date-time"},
        "mode": {"type": "string", "enum": ["local", "local_demo"]},
    }
    for field in _OBJECT_FIELDS:
        properties[field] = {"type": "object"}
    for field in _LIST_FIELDS:
        properties[field] = {"type": "array"}
    return {
        "schema": "codetrials-unified-console-state",
        "schema_version": SCHEMA_VERSION,
        "description": (
            "Source-free unified console state. Categories, buckets, hashes, reason codes, and "
            "timestamps only — never source code, prompts, diffs, logs, or secrets."
        ),
        "required": list(TOP_LEVEL_FIELDS),
        "properties": properties,
    }


def validate_state_schema(document: object) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if not isinstance(document, dict):
        return False, ["schema is not a mapping"]
    data = cast("dict[str, object]", document)
    if data.get("schema") != "codetrials-unified-console-state":
        errors.append("missing or wrong schema name")
    if data.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION}")
    required = data.get("required")
    if not isinstance(required, list) or set(
        cast("list[object]", required)
    ) != set(TOP_LEVEL_FIELDS):
        errors.append("required fields do not match the canonical model")
    return (not errors), errors


def validate_state(state: object) -> dict[str, object]:
    """Validate a console state document; returns public-safe validity + missing/invalid fields."""
    if not isinstance(state, dict):
        return {"valid": False, "missing": list(TOP_LEVEL_FIELDS), "invalid": [], "unknown": []}
    data = cast("dict[str, object]", state)
    missing = [field for field in TOP_LEVEL_FIELDS if field not in data]
    invalid: list[str] = []
    if "schema_version" in data and data["schema_version"] != SCHEMA_VERSION:
        invalid.append("schema_version")
    for field in _OBJECT_FIELDS:
        if field in data and not isinstance(data[field], dict):
            invalid.append(field)
    for field in _LIST_FIELDS:
        if field in data and not isinstance(data[field], list):
            invalid.append(field)
    unknown = sorted(field for field in data if field not in KNOWN_FIELDS and field != "mode")
    ok = not missing and not invalid
    return {
        "valid": ok,
        "missing": missing,
        "invalid": sorted(set(invalid)),
        "unknown": unknown,
        "state": "console_state_valid" if ok else "console_state_invalid",
    }


def explain_state(state: object) -> str:
    result = validate_state(state)
    status = "valid" if result["valid"] else "INVALID"
    data = cast("dict[str, object]", state) if isinstance(state, dict) else {}
    sessions = data.get("sessions")
    incidents = data.get("incidents")
    session_count = len(cast("list[object]", sessions)) if isinstance(sessions, list) else 0
    incident_count = len(cast("list[object]", incidents)) if isinstance(incidents, list) else 0
    return (
        f"Unified console state v{SCHEMA_VERSION}: {status}. "
        f"{session_count} session(s), {incident_count} incident(s). "
        "Source-free: categories, buckets, hashes, reason codes, and timestamps only."
    )
