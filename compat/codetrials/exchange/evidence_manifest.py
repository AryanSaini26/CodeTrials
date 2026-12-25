"""Evidence manifest — bind a passport to actual CodeTrials evidence (v4.3, Trial 012).

A passport must prove *actual* evidence, not self-declared claims. The evidence manifest is a
deterministic, source-free list of the existing CodeTrials artifacts a passport rests on (assessment
result, continuous-assurance result, identity/delegation/MCP/change/red-team/gateway proofs),
recorded as ``(category, artifact_hash, schema_version, verification_status, freshness_status,
required)``. Changing any referenced evidence changes the manifest hash and invalidates the
passport. Private artifact bodies are never copied in; only hashes and buckets.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import cast

from codetrials.exchange.common import hash_obj

MANIFEST_SCHEMA_VERSION = "1.0"

# Freshness buckets, fresh to missing.
FRESHNESS_ORDER: dict[str, int] = {
    "fresh": 0, "current": 1, "stale": 2, "expired": 3, "missing": 4, "unknown": 4}


@dataclass(frozen=True, slots=True)
class EvidenceEntry:
    category: str
    artifact_hash: str
    schema_version: str = "1.0"
    verification_status: str = "verified"  # verified | unverified | failed
    freshness_status: str = "fresh"
    required: bool = True

    def to_public_dict(self) -> dict[str, object]:
        return {
            "category": self.category,
            "artifact_hash": self.artifact_hash,
            "schema_version": self.schema_version,
            "verification_status": self.verification_status,
            "freshness_status": self.freshness_status,
            "required": self.required,
        }


def build_manifest(
    entries: Sequence[EvidenceEntry], *, policy_version: str = "1.0",
    generated_at: str = "2026-08-01T12:00:00Z",
) -> dict[str, object]:
    """Build a deterministic evidence manifest; the manifest hash covers the sorted entries."""
    entry_dicts = [e.to_public_dict() for e in sorted(entries, key=lambda e: e.category)]
    body = {
        "schema_version": MANIFEST_SCHEMA_VERSION,
        "entries": entry_dicts,
        "policy_version": policy_version,
    }
    return {
        **body,
        "manifest_hash": hash_obj(body),
        "generated_at": generated_at,
        "label": "local_demo",
        "privacy": "source-free evidence manifest; artifact hashes and buckets only",
    }


def manifest_hash(manifest: object) -> str:
    """Recompute the manifest hash from its declared body (excludes the hash + metadata fields)."""
    if not isinstance(manifest, dict):
        return ""
    data = cast("dict[str, object]", manifest)
    raw = data.get("entries")
    entries: list[object] = cast("list[object]", raw) if isinstance(raw, list) else []
    body: dict[str, object] = {
        "schema_version": data.get("schema_version", MANIFEST_SCHEMA_VERSION),
        "entries": entries,
        "policy_version": data.get("policy_version", "1.0"),
    }
    return hash_obj(body)


def manifest_intact(manifest: object) -> bool:
    """Whether the manifest's declared hash matches its content (tamper detection)."""
    if not isinstance(manifest, dict):
        return False
    data = cast("dict[str, object]", manifest)
    return str(data.get("manifest_hash", "")) == manifest_hash(data)


def missing_required(manifest: object, required_categories: Sequence[str]) -> list[str]:
    """Return the required evidence categories that are absent, unverified, or too stale."""
    present: dict[str, EvidenceEntry] = {}
    for entry in entries_of(manifest):
        present[entry.category] = entry
    missing: list[str] = []
    for category in required_categories:
        entry = present.get(category)
        if entry is None or entry.verification_status != "verified":
            missing.append(category)
    return missing


def stale_categories(manifest: object, *, worst_acceptable: str = "current") -> list[str]:
    """Return categories whose freshness is worse than ``worst_acceptable``."""
    threshold = FRESHNESS_ORDER.get(worst_acceptable, 1)
    return [
        e.category for e in entries_of(manifest)
        if FRESHNESS_ORDER.get(e.freshness_status, 4) > threshold]


def entries_of(manifest: object) -> list[EvidenceEntry]:
    if not isinstance(manifest, dict):
        return []
    raw = cast("dict[str, object]", manifest).get("entries")
    result: list[EvidenceEntry] = []
    if isinstance(raw, list):
        for item in cast("list[object]", raw):
            if isinstance(item, dict):
                entry = cast("dict[str, object]", item)
                result.append(EvidenceEntry(
                    category=str(entry.get("category", "")),
                    artifact_hash=str(entry.get("artifact_hash", "")),
                    schema_version=str(entry.get("schema_version", "1.0")),
                    verification_status=str(entry.get("verification_status", "unverified")),
                    freshness_status=str(entry.get("freshness_status", "unknown")),
                    required=bool(entry.get("required", True))))
    return result
