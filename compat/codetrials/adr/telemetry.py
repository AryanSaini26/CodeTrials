"""ADR telemetry manifest: which sources were ingested, and their public-safe fingerprints.

The manifest is the entry point of the ADR pipeline. It records, per source, whether telemetry was
present, missing, or malformed, plus a content hash and category count. Missing sources are recorded
(not fatal). Public-safe: no raw data, only categories, hashes, and status.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

from codetrials.adr.common import hash_obj, make_id
from codetrials.adr.ingest import SOURCE_LOCATIONS, ingest_all
from codetrials.adr.reasons import TELEMETRY_SOURCES

SCHEMA_VERSION = "1.0"


def build_manifest(repo_root: Path, from_base: Path) -> dict[str, object]:
    """Build a telemetry manifest by ingesting all sources under ``from_base``."""
    ingested = ingest_all(repo_root, from_base)
    entries: list[dict[str, object]] = []
    present = 0
    for source in TELEMETRY_SOURCES:
        projection = ingested[source]
        is_present = bool(projection.get("present"))
        present += 1 if is_present else 0
        entries.append({
            "source": source,
            "status": projection.get("status", "missing"),
            "present": is_present,
            "location": SOURCE_LOCATIONS[source],
            "category_count": len(projection.get("categories", []) or []),  # type: ignore[arg-type]
            "content_hash": hash_obj(projection.get("projection", {})),
        })
    manifest: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "adr_telemetry_manifest",
        "sources_total": len(TELEMETRY_SOURCES),
        "sources_present": present,
        "state": "adr_telemetry_ingested" if present else "adr_ready",
        "entries": entries,
        "public_safe_summary": (
            f"{present}/{len(TELEMETRY_SOURCES)} telemetry sources present"),
    }
    manifest["manifest_id"] = make_id("ctadrman", manifest["entries"])
    return manifest


def validate_manifest(manifest: object) -> tuple[bool, list[str]]:
    """Validate a telemetry manifest. Returns (ok, errors)."""
    errors: list[str] = []
    if not isinstance(manifest, dict):
        return False, ["manifest is not an object"]
    data = cast("dict[str, object]", manifest)
    for field in ("schema_version", "kind", "entries", "sources_total"):
        if field not in data:
            errors.append(f"missing field: {field}")
    if data.get("kind") != "adr_telemetry_manifest":
        errors.append("kind must be adr_telemetry_manifest")
    entries = data.get("entries")
    if not isinstance(entries, list):
        errors.append("entries must be a list")
    else:
        known = set(TELEMETRY_SOURCES)
        for raw_entry in cast("list[object]", entries):
            if not isinstance(raw_entry, dict):
                errors.append("entry is not an object")
                continue
            entry = cast("dict[str, object]", raw_entry)
            source = entry.get("source")
            if source not in known:
                errors.append(f"unknown source: {source}")
            if entry.get("status") not in ("present", "missing", "malformed"):
                errors.append(f"invalid status for {source}")
    return (not errors), errors


def is_valid_manifest(manifest: object) -> bool:
    return validate_manifest(manifest)[0]


def manifest_summary(manifest: dict[str, object]) -> str:
    present = manifest.get("sources_present", 0)
    total = manifest.get("sources_total", 0)
    return f"telemetry manifest: {present}/{total} sources present"
