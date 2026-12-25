"""Telemetry schema migration and compatibility (Phase 16).

Supports forward evolution of the canonical telemetry schema. Migration bumps the schema version
and applies conservative field defaults; unknown future fields are preserved but flagged. Nothing
here stores raw content — migration operates on category/bucket/hash events only.
"""

from __future__ import annotations

from codetrials.sensor.schema import KNOWN_FIELDS, SCHEMA_VERSION

KNOWN_VERSIONS: tuple[str, ...] = ("1.0", "1.1")

# Fields introduced in each version beyond 1.0 (added with conservative defaults on migration).
_ADDED_FIELDS: dict[str, dict[str, object]] = {
    "1.1": {"confidence_bucket": "unknown"},
}


def _migrate_one(event: dict[str, object], to_version: str) -> dict[str, object]:
    migrated = dict(event)
    migrated["schema_version"] = to_version
    for version, fields in _ADDED_FIELDS.items():
        if version <= to_version:
            for key, default in fields.items():
                migrated.setdefault(key, default)
    return migrated


def migrate_events(
    events: list[dict[str, object]], from_version: str, to_version: str,
) -> dict[str, object]:
    """Migrate canonical events from one schema version to another."""
    if to_version not in KNOWN_VERSIONS:
        return {
            "state": "sensor_schema_invalid",
            "error": "unknown_target_version",
            "from_version": from_version,
            "to_version": to_version,
            "events": events,
        }
    migrated = [_migrate_one(event, to_version) for event in events]
    return {
        "state": "sensor_schema_valid",
        "from_version": from_version,
        "to_version": to_version,
        "event_count": len(migrated),
        "events": migrated,
    }


def compatibility_report(events: list[dict[str, object]]) -> dict[str, object]:
    """Report per-event schema compatibility, handling unknown future fields conservatively."""
    by_version: dict[str, int] = {}
    future_fields: set[str] = set()
    unknown_versions = 0
    for event in events:
        version = str(event.get("schema_version", "unknown"))
        by_version[version] = by_version.get(version, 0) + 1
        if version not in KNOWN_VERSIONS:
            unknown_versions += 1
        for key in event:
            if key not in KNOWN_FIELDS and not _is_known_extension(key):
                future_fields.add(key)
    return {
        "current_version": SCHEMA_VERSION,
        "known_versions": list(KNOWN_VERSIONS),
        "by_version": by_version,
        "unknown_version_count": unknown_versions,
        "future_fields": sorted(future_fields),
        "compatible": unknown_versions == 0,
        "state": "sensor_schema_valid" if unknown_versions == 0 else "sensor_schema_invalid",
    }


_KNOWN_EXTENSIONS: frozenset[str] = frozenset({
    "confidence_bucket", "github_event_type", "ci_category", "conclusion_bucket",
    "command_category", "duration_bucket", "exit_status_bucket", "file_operation_category",
    "network_category", "mode", "executed", "suppressed", "required", "delivery_hash"})


def _is_known_extension(key: str) -> bool:
    for fields in _ADDED_FIELDS.values():
        if key in fields:
            return True
    return key in _KNOWN_EXTENSIONS
