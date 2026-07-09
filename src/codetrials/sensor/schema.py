"""Canonical source-free agent telemetry schema (Phase 3).

Defines the one canonical event model used across GitHub, MCP, CI, local-agent, Gateway, ADR, and
Trust telemetry. The schema is deliberately category/bucket/hash-only: every field is an enum,
a hash, a data label, or a timestamp. There is no field that can carry source code, prompts,
diffs, logs, secrets, file paths, or repo names.
"""

from __future__ import annotations

from typing import cast

from codetrials.sensor.reasons import (
    AGENT_CATEGORIES,
    CREDENTIAL_SCOPE_CATEGORIES,
    DATA_LABELS,
    DECISION_CATEGORIES,
    EVENT_CATEGORIES,
    PERMISSION_CATEGORIES,
    RISK_BUCKETS,
    SERVER_CATEGORIES,
    SOURCE_SYSTEMS,
    TOOL_CATEGORIES,
)

SCHEMA_VERSION = "1.0"

# Fields whose value must be one of a fixed enum.
_ENUM_FIELDS: dict[str, tuple[str, ...]] = {
    "source_system": SOURCE_SYSTEMS,
    "event_category": EVENT_CATEGORIES,
    "agent_category": AGENT_CATEGORIES,
    "tool_category": TOOL_CATEGORIES,
    "server_category": SERVER_CATEGORIES,
    "permission_category": PERMISSION_CATEGORIES,
    "credential_scope_category": CREDENTIAL_SCOPE_CATEGORIES,
    "decision_category": DECISION_CATEGORIES,
    "risk_bucket": RISK_BUCKETS,
}

# Hash / id / timestamp fields (opaque strings, never raw content).
_HASH_FIELDS: tuple[str, ...] = (
    "event_id",
    "trace_id",
    "session_hash",
    "agent_identity_hash",
    "artifact_hash",
)

_TIMESTAMP_FIELDS: tuple[str, ...] = ("created_at",)

REQUIRED_FIELDS: tuple[str, ...] = (
    "event_id",
    "schema_version",
    "trace_id",
    "session_hash",
    "source_system",
    "event_category",
    "agent_category",
    "agent_identity_hash",
    "tool_category",
    "server_category",
    "permission_category",
    "credential_scope_category",
    "data_labels",
    "decision_category",
    "risk_bucket",
    "artifact_hash",
    "created_at",
)

# The full set of known fields (used to flag unknown fields conservatively).
KNOWN_FIELDS: frozenset[str] = frozenset(REQUIRED_FIELDS)


def export_schema() -> dict[str, object]:
    """Return the canonical telemetry schema document (public-safe, enums + hashes only)."""
    properties: dict[str, object] = {
        "schema_version": {"type": "string", "const": SCHEMA_VERSION},
        "data_labels": {"type": "array", "item_enum": list(DATA_LABELS)},
    }
    for field in _HASH_FIELDS:
        properties[field] = {"type": "string", "format": "hash"}
    for field in _TIMESTAMP_FIELDS:
        properties[field] = {"type": "string", "format": "date-time"}
    for field, values in _ENUM_FIELDS.items():
        properties[field] = {"type": "string", "enum": list(values)}
    return {
        "schema": "codetrials-agent-telemetry",
        "schema_version": SCHEMA_VERSION,
        "description": (
            "Source-free canonical AI-agent telemetry event. Categories, buckets, hashes, "
            "labels, and timestamps only — never source code, prompts, diffs, logs, or secrets."
        ),
        "required": list(REQUIRED_FIELDS),
        "properties": properties,
    }


def validate_schema(document: object) -> tuple[bool, list[str]]:
    """Validate a schema document (not an event) for structural correctness."""
    errors: list[str] = []
    if not isinstance(document, dict):
        return False, ["schema is not a mapping"]
    data = cast("dict[str, object]", document)
    if data.get("schema") != "codetrials-agent-telemetry":
        errors.append("missing or wrong schema name")
    if data.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION}")
    required = data.get("required")
    if not isinstance(required, list) or set(
        cast("list[object]", required)
    ) != set(REQUIRED_FIELDS):
        errors.append("required fields do not match the canonical model")
    if not isinstance(data.get("properties"), dict):
        errors.append("missing properties mapping")
    return (not errors), errors


def validate_event(event: object) -> dict[str, object]:
    """Validate a single event against the canonical schema.

    Returns a public-safe result: valid flag, missing fields, invalid fields, and unknown fields.
    """
    if not isinstance(event, dict):
        return {"valid": False, "missing": list(REQUIRED_FIELDS), "invalid": [], "unknown": []}
    data = cast("dict[str, object]", event)
    missing = [field for field in REQUIRED_FIELDS if field not in data]
    invalid: list[str] = []
    for field, values in _ENUM_FIELDS.items():
        if field in data and data[field] not in values:
            invalid.append(field)
    if "schema_version" in data and data["schema_version"] != SCHEMA_VERSION:
        invalid.append("schema_version")
    labels = data.get("data_labels")
    if "data_labels" in data and (
        not isinstance(labels, list)
        or any(label not in DATA_LABELS for label in cast("list[object]", labels))
    ):
        invalid.append("data_labels")
    for field in (*_HASH_FIELDS, *_TIMESTAMP_FIELDS):
        if field in data and not isinstance(data[field], str):
            invalid.append(field)
    unknown = sorted(field for field in data if field not in KNOWN_FIELDS)
    return {
        "valid": not missing and not invalid,
        "missing": missing,
        "invalid": sorted(set(invalid)),
        "unknown": unknown,
    }


def explain_schema(document: object) -> str:
    ok, errors = validate_schema(document)
    status = "valid" if ok else "INVALID"
    return (
        f"Agent telemetry schema v{SCHEMA_VERSION}: {status}. "
        f"{len(REQUIRED_FIELDS)} required fields; {len(_ENUM_FIELDS)} enum-constrained categories, "
        f"{len(_HASH_FIELDS)} hash fields, {len(_TIMESTAMP_FIELDS)} timestamp. "
        "Source-free by construction: no field can carry raw code, prompts, diffs, or secrets."
        + ("" if ok else f" Errors: {', '.join(errors)}.")
    )
