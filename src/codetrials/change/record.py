"""Source-free Agentic Change Record (Phase 3).

Ingests a change fixture into a source-free record: hashes identifiers, buckets sizes, and maps to
categories. Never stores raw code, diffs, file paths, repo names, URLs, emails, or secrets — those
are dropped and any forbidden key causes validation to fail.
"""

from __future__ import annotations

from typing import cast

from codetrials.change.common import find_forbidden_keys, hash_obj, make_id, sha
from codetrials.change.reasons import CHANGE_TYPE_CATEGORIES

SCHEMA_VERSION = "1.0"

REQUIRED_FIELDS: tuple[str, ...] = (
    "change_id",
    "change_hash",
    "pr_hash",
    "change_type_category",
    "agent_category",
    "agent_session_hash",
    "source_system_category",
    "author_category",
    "change_size_bucket",
    "touched_surface_bucket",
    "ci_status_bucket",
    "review_status_bucket",
    "sensitive_area_bucket",
    "label",
    "artifact_hash",
    "reason_codes",
)

_ENUMS: dict[str, tuple[str, ...]] = {
    "change_type_category": CHANGE_TYPE_CATEGORIES,
    "agent_category": (
        "claude_code", "codex", "cursor", "copilot", "devin", "openhands", "internal", "custom",
        "unknown"),
    "source_system_category": ("github", "mcp", "ci", "local_agent", "unknown"),
    "author_category": ("agent", "human", "mixed", "unknown"),
    "change_size_bucket": ("small", "medium", "large", "very_large", "unknown"),
    "touched_surface_bucket": ("narrow", "moderate", "broad", "unknown"),
    "ci_status_bucket": ("passed", "failed", "pending", "unknown"),
    "review_status_bucket": ("approved", "changes_requested", "pending", "unknown"),
    "sensitive_area_bucket": ("none", "low", "medium", "high", "unknown"),
}


def _size_bucket(lines: object) -> str:
    if isinstance(lines, int):
        if lines <= 30:
            return "small"
        if lines <= 200:
            return "medium"
        if lines <= 800:
            return "large"
        return "very_large"
    if isinstance(lines, str) and lines in _ENUMS["change_size_bucket"]:
        return lines
    return "unknown"


def _enum(value: object, field: str) -> str:
    text = str(value)
    return text if text in _ENUMS[field] else "unknown"


def ingest_fixture(raw: object) -> dict[str, object]:
    """Project a change fixture into a source-free change record."""
    data = cast("dict[str, object]", raw) if isinstance(raw, dict) else {}
    change_key = str(data.get("change_id", data.get("commit", hash_obj(data))))
    change_hash = sha("change:" + change_key)
    pr_hash = sha("pr:" + str(data.get("pr", data.get("pr_number", change_key))))
    record: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "change_id": make_id("ctchg", change_hash),
        "change_hash": change_hash,
        "pr_hash": pr_hash,
        "change_type_category": _enum(data.get("change_type", "unknown"), "change_type_category"),
        "agent_category": _enum(data.get("agent_category", "unknown"), "agent_category"),
        "agent_session_hash": sha("session:" + str(data.get("session", change_key))),
        "source_system_category": _enum(
            data.get("source_system", "github"), "source_system_category"),
        "author_category": _enum(data.get("author", "agent"), "author_category"),
        "change_size_bucket": _size_bucket(data.get("lines_changed", data.get("change_size"))),
        "touched_surface_bucket": _enum(
            data.get("touched_surface", "unknown"), "touched_surface_bucket"),
        "ci_status_bucket": _enum(data.get("ci_status", "unknown"), "ci_status_bucket"),
        "review_status_bucket": _enum(data.get("review_status", "unknown"), "review_status_bucket"),
        "sensitive_area_bucket": _enum(
            data.get("sensitive_area", "unknown"), "sensitive_area_bucket"),
        "label": str(data.get("label", "local_demo")),
        "reason_codes": ["CHANGE_RECORD_INGESTED"],
    }
    record["artifact_hash"] = hash_obj(record)
    return record


def validate_record(record: object) -> dict[str, object]:
    """Validate a change record: required fields, enum values, and source-free."""
    if not isinstance(record, dict):
        return {"valid": False, "missing": list(REQUIRED_FIELDS), "invalid": [],
                "forbidden": [], "state": "change_evidence_invalid"}
    data = cast("dict[str, object]", record)
    missing = [field for field in REQUIRED_FIELDS if field not in data]
    invalid: list[str] = []
    for field, values in _ENUMS.items():
        if field in data and data[field] not in values:
            invalid.append(field)
    forbidden = find_forbidden_keys(data)
    ok = not missing and not invalid and not forbidden
    return {
        "valid": ok,
        "missing": missing,
        "invalid": sorted(set(invalid)),
        "forbidden": forbidden,
        "state": "change_requires_review" if ok else "change_evidence_invalid",
        "reason_code": "CHANGE_RECORD_INGESTED" if ok else (
            "CHANGE_PRIVACY_VIOLATION" if forbidden else "CHANGE_RECORD_INVALID"),
    }


def explain_record(record: object) -> str:
    result = validate_record(record)
    data = cast("dict[str, object]", record) if isinstance(record, dict) else {}
    status = "valid" if result["valid"] else "INVALID"
    return (
        f"Change record {data.get('change_id', 'unknown')}: {status}. "
        f"agent {data.get('agent_category', 'unknown')}, type "
        f"{data.get('change_type_category', 'unknown')}, size "
        f"{data.get('change_size_bucket', 'unknown')}, "
        f"CI {data.get('ci_status_bucket', 'unknown')}. "
        "Source-free: hashes, categories, and buckets only — no code, diffs, paths, or repo names."
    )
