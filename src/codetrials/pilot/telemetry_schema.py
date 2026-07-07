"""Versioned telemetry schema registry for Production Pilot Runtime."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

SCHEMA_VERSION = "2.7"
SCHEMA_CATEGORIES: tuple[str, ...] = (
    "github_event",
    "mcp_event",
    "ci_event",
    "agent_event",
    "gateway_event",
    "adr_event",
    "trust_event",
    "privacy_event",
    "unknown",
)

_COMMON_FIELDS = ("schema_version", "event_type")


def build_schema() -> dict[str, object]:
    """Build the public, source-free pilot telemetry schema registry."""
    return {
        "schema_version": SCHEMA_VERSION,
        "privacy_profile": "source-free",
        "categories": list(SCHEMA_CATEGORIES),
        "common_fields": list(_COMMON_FIELDS),
        "event_shapes": {
            "github_event": {
                "required": ["event", "action", "agent_like"],
                "forbidden": ["raw_body", "path", "email", "name"],
            },
            "mcp_event": {
                "required": [
                    "event_type",
                    "tool_category",
                    "permission_category",
                    "request_hash",
                    "response_hash",
                ],
                "forbidden": ["request", "response", "raw_input", "raw_output"],
            },
            "ci_event": {
                "required": ["event_type", "status", "workflow_bucket"],
                "forbidden": ["raw_log", "path", "workflow_yaml", "email", "name"],
            },
            "agent_event": {
                "required": ["event_type", "agent_category", "outcome"],
                "forbidden": ["prompt", "completion", "terminal_output", "path"],
            },
            "gateway_event": {
                "required": ["decision", "reason_codes"],
                "forbidden": ["secret", "credential", "raw_payload"],
            },
            "adr_event": {
                "required": ["incident_bucket", "risk_bucket"],
                "forbidden": ["raw_log", "stack_trace", "source_code"],
            },
            "trust_event": {
                "required": ["control_id", "status"],
                "forbidden": ["customer_name", "email", "raw_evidence"],
            },
            "privacy_event": {
                "required": ["policy_profile", "valid"],
                "forbidden": ["secret", "raw_content", "source_code"],
            },
            "unknown": {
                "required": ["event_type"],
                "forbidden": ["raw_payload", "secret", "source_code"],
            },
        },
    }


def write_schema(out: Path) -> dict[str, object]:
    schema = build_schema()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(schema, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return schema


def load_schema(path: Path) -> dict[str, object]:
    payload_obj: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload_obj, dict):
        raise ValueError("telemetry schema must be a JSON object")
    return cast(dict[str, object], payload_obj)


def validate_schema(schema: dict[str, object]) -> list[str]:
    errors: list[str] = []
    if schema.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION}")
    categories = schema.get("categories")
    if not isinstance(categories, list):
        errors.append("categories must be a list")
        categories = []
    category_values = [str(category) for category in cast(list[object], categories)]
    missing = [category for category in SCHEMA_CATEGORIES if category not in category_values]
    if missing:
        errors.append(f"missing categories: {', '.join(missing)}")
    event_shapes = schema.get("event_shapes")
    if not isinstance(event_shapes, dict):
        errors.append("event_shapes must be an object")
        return errors
    event_shapes_map = cast(dict[str, object], event_shapes)
    for category in SCHEMA_CATEGORIES:
        shape = event_shapes_map.get(category)
        if not isinstance(shape, dict):
            errors.append(f"{category} shape must be an object")
            continue
        shape_map = cast(dict[str, object], shape)
        if not isinstance(shape_map.get("required"), list):
            errors.append(f"{category}.required must be a list")
        if not isinstance(shape_map.get("forbidden"), list):
            errors.append(f"{category}.forbidden must be a list")
    return errors


def explain_schema(schema: dict[str, object]) -> str:
    categories = schema.get("categories", [])
    category_count = len(cast(list[object], categories)) if isinstance(categories, list) else 0
    return (
        f"Telemetry schema {schema.get('schema_version', 'unknown')} defines "
        f"{category_count} source-free event categories. Each category lists required public "
        "fields and forbidden raw/private fields before downstream ADR, Trust, and reporting use."
    )
