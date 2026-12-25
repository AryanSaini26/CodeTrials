"""Trust Center feed adapter for Production Pilot Runtime evidence."""

from __future__ import annotations

import json
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.pilot.runtime_store import pilot_latest, public_safe
from codetrials.pilot.telemetry_normalizer import load_normalized, validate_normalized
from codetrials.trust.evidence import index_evidence
from codetrials.trust.freshness import compute_freshness

SCHEMA_VERSION = "2.7"


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _write_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_pilot_telemetry_evidence(latest: Path) -> dict[str, object]:
    """Write a source-free pilot telemetry evidence artifact into the pilot latest dir."""
    normalized = latest / "normalized-telemetry.json"
    if not normalized.is_file():
        evidence: dict[str, object] = {
            "schema_version": SCHEMA_VERSION,
            "kind": "pilot_telemetry_evidence",
            "status": "missing",
            "event_count": 0,
            "source_counts": {},
            "risk_counts": {},
            "created_at": _now(),
            "public_safe_summary": "pilot telemetry missing",
        }
    else:
        document = load_normalized(normalized)
        errors = validate_normalized(document)
        if errors:
            raise ValueError("; ".join(errors))
        events = cast(list[dict[str, object]], document.get("events", []) or [])
        risks = Counter(str(event.get("risk_bucket", "unknown")) for event in events)
        source_counts = document.get("source_counts", {})
        evidence = {
            "schema_version": SCHEMA_VERSION,
            "kind": "pilot_telemetry_evidence",
            "status": "present",
            "event_count": len(events),
            "source_counts": source_counts if isinstance(source_counts, dict) else {},
            "risk_counts": dict(sorted(risks.items())),
            "created_at": _now(),
            "public_safe_summary": (
                f"pilot telemetry evidence: {len(events)} source-free event(s)"),
        }
    if not public_safe(evidence):  # pragma: no cover - defensive
        raise ValueError("pilot telemetry evidence contains forbidden private fields")
    _write_json(latest / "pilot-telemetry.json", evidence)
    return evidence


def build_trust_feed(
    repo_root: Path,
    out: Path,
    *,
    from_base: Path | None = None,
) -> dict[str, object]:
    """Build and write a Trust Center pilot feed from indexed local evidence."""
    latest = pilot_latest(repo_root)
    telemetry = write_pilot_telemetry_evidence(latest)
    base = from_base or (repo_root / ".codetrials")
    index = index_evidence(repo_root, base)
    freshness = compute_freshness(index)
    entries = cast(list[dict[str, object]], index.get("entries", []) or [])
    pilot_entries = [entry for entry in entries if entry.get("source_system") == "pilot"]
    categories = {str(entry.get("evidence_category", "unknown")) for entry in pilot_entries}
    feed: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "trust_pilot_feed",
        "pilot_latest": str(latest),
        "pilot_evidence_count": len(pilot_entries),
        "pilot_evidence_categories": sorted(categories),
        "pilot_has_proof": "proof" in categories,
        "pilot_has_report": "report" in categories,
        "pilot_has_telemetry": "telemetry" in categories,
        "telemetry_status": telemetry["status"],
        "evidence_index": index,
        "freshness": freshness,
        "privacy": (
            "source-free; evidence names, hashes, categories, proof status, and freshness only"),
        "public_safe_summary": (
            f"Trust pilot feed indexed {len(pilot_entries)} pilot evidence item(s)"),
    }
    if not public_safe(feed):  # pragma: no cover - defensive
        raise ValueError("Trust pilot feed contains forbidden private fields")
    _write_json(out, feed)
    return feed
