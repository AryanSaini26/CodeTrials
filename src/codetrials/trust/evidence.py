"""Trust evidence index (Phase 3).

Scans ``.codetrials/<area>/latest`` (and ``.codetrials/readiness``) for governance-relevant
evidence — proofs, audit logs, policies, reports, readiness, incidents — and builds a public-safe
index. Proof signatures are verified **generically**: every CodeTrials proof signs its
dict-without-signature with the same ``sign_canonical``, so recomputing over the stored dict minus
its ``signature`` verifies any area's proof without coupling to its dataclass. Missing evidence is
recorded, not hidden; invalid proofs are represented honestly.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.trust.common import find_forbidden_keys, hash_obj, make_id, sha, verify_signature

SCHEMA_VERSION = "1.0"

# Directory name under ``.codetrials`` -> source system.
_SOURCE_DIRS: dict[str, str] = {
    "pilot": "pilot",
    "adr": "adr",
    "gateway": "gateway",
    "enterprise": "enterprise",
    "redteam": "redteam",
    "skillchain": "skillchain",
    "workgraph": "workgraph",
    "agentops": "agentops",
}

# Default freshness window (days) used at index time; the freshness engine can override per policy.
_DEFAULT_WINDOW_DAYS = 30


def _proof_status(data: dict[str, object]) -> str:
    signature = data.get("signature")
    if not isinstance(signature, str) or not signature:
        return "unknown"
    body = {k: v for k, v in data.items() if k != "signature"}
    return "valid" if verify_signature(body, signature) else "invalid"


def _created_at(data: dict[str, object] | None, path: Path) -> str:
    if isinstance(data, dict):
        created = data.get("created_at")
        if isinstance(created, str) and created:
            return created
    try:
        return datetime.fromtimestamp(path.stat().st_mtime, tz=UTC).isoformat()
    except OSError:  # pragma: no cover - defensive
        return ""


def _freshness_bucket(created_at: str, *, now: datetime, window_days: int) -> str:
    if not created_at:
        return "unknown"
    try:
        created = datetime.fromisoformat(created_at)
    except ValueError:
        return "unknown"
    if created.tzinfo is None:
        created = created.replace(tzinfo=UTC)
    age_days = (now - created).total_seconds() / 86400.0
    if age_days < 0:
        return "unknown"
    if age_days < window_days / 2:
        return "fresh"
    if age_days < window_days:
        return "current"
    return "stale"


def _entry(
    source_system: str, category: str, path: Path, *, now: datetime
) -> dict[str, object]:
    data: dict[str, object] | None = None
    proof_status = "unknown"
    if path.suffix == ".json":
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data = cast("dict[str, object]", loaded)
        except (OSError, json.JSONDecodeError):
            data = None
    if category == "proof" and data is not None:
        proof_status = _proof_status(data)
    elif category == "proof":
        proof_status = "unknown"
    artifact_hash = sha(path.read_bytes().hex()) if path.is_file() else hash_obj(None)
    created_at = _created_at(data, path)
    freshness = _freshness_bucket(created_at, now=now, window_days=_DEFAULT_WINDOW_DAYS)
    return {
        "evidence_id": make_id("cttrustev", {"source": source_system, "name": path.name}),
        "schema_version": SCHEMA_VERSION,
        "source_system": source_system,
        "evidence_category": category,
        "artifact_name": path.name,
        "artifact_hash": artifact_hash,
        "proof_status": proof_status if category == "proof" else "unknown",
        "created_at": created_at,
        "freshness_bucket": freshness,
        "public_safe_summary": (
            f"{source_system} {category}: proof {proof_status}, {freshness}"),
    }


def _classify(name: str) -> str | None:
    if name.endswith("-proof.json") or name == "install-proof.json":
        return "proof"
    if name.endswith(".jsonl") and "audit" in name:
        return "audit_log"
    if name.endswith((".yaml", ".yml")) and "policy" in name:
        return "policy"
    if name.endswith(".json") and "telemetry" in name:
        return "telemetry"
    if "incident" in name and name.endswith(".json"):
        return "incident"
    if name.endswith(("-report.json", "-report.html", "-report.md")):
        return "report"
    return None


def index_evidence(repo_root: Path, from_base: Path) -> dict[str, object]:
    """Build a public-safe evidence index from ``from_base`` (a ``.codetrials`` directory)."""
    now = datetime.now(UTC)
    entries: list[dict[str, object]] = []
    for dirname, source_system in _SOURCE_DIRS.items():
        latest = from_base / dirname / "latest"
        if not latest.is_dir():
            continue
        for path in sorted(latest.iterdir()):
            if not path.is_file():
                continue
            category = _classify(path.name)
            if category is None:
                continue
            entries.append(_entry(source_system, category, path, now=now))

    readiness = from_base / "readiness"
    if readiness.is_dir():
        for path in sorted(readiness.glob("*.json")):
            entries.append(_entry("unknown", "readiness", path, now=now))

    entries.sort(key=lambda e: (str(e["source_system"]), str(e["artifact_name"])))
    proof_entries = [e for e in entries if e["evidence_category"] == "proof"]
    index: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "trust_evidence_index",
        "state": "trust_evidence_indexed" if entries else "trust_evidence_missing",
        "evidence_count": len(entries),
        "proof_count": len(proof_entries),
        "valid_proofs": sum(1 for e in proof_entries if e["proof_status"] == "valid"),
        "invalid_proofs": sum(1 for e in proof_entries if e["proof_status"] == "invalid"),
        "source_systems": sorted({str(e["source_system"]) for e in entries}),
        "entries": entries,
    }
    index["index_hash"] = hash_obj(entries)
    index["index_id"] = make_id("cttrustidx", index["index_hash"])
    if find_forbidden_keys(index):  # pragma: no cover - defensive
        index["entries"] = []
        index["redaction_applied"] = True
    return index


def verify_index(index: object) -> dict[str, object]:
    """Verify an evidence index by recomputing its hash from entries."""
    if not isinstance(index, dict):
        return {"valid": False, "reason": "not_an_object"}
    data = cast("dict[str, object]", index)
    entries_raw = data.get("entries")
    if not isinstance(entries_raw, list):
        return {"valid": False, "reason": "no_entries"}
    entries = cast("list[object]", entries_raw)
    recomputed = hash_obj(entries)
    valid = recomputed == str(data.get("index_hash"))
    return {"valid": valid, "reason": "" if valid else "index_hash_mismatch",
            "evidence_count": len(entries)}


def find_evidence(index: dict[str, object], evidence_id: str) -> dict[str, object] | None:
    for entry in cast("list[dict[str, object]]", index.get("entries", []) or []):
        if entry.get("evidence_id") == evidence_id:
            return entry
    return None


def explain_index(index: dict[str, object]) -> dict[str, object]:
    entries = cast("list[dict[str, object]]", index.get("entries", []) or [])
    by_category: dict[str, int] = {}
    for entry in entries:
        category = str(entry.get("evidence_category"))
        by_category[category] = by_category.get(category, 0) + 1
    return {
        "evidence_count": index.get("evidence_count"),
        "proof_count": index.get("proof_count"),
        "valid_proofs": index.get("valid_proofs"),
        "invalid_proofs": index.get("invalid_proofs"),
        "by_category": by_category,
        "forbidden_keys": find_forbidden_keys(index),
    }
