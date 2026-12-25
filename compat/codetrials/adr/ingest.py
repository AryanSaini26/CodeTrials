"""Unified telemetry ingestion for ADR (v2.5).

Reads each existing system's ``.codetrials/<area>/latest`` projection and extracts a **public-safe**
telemetry view: categories, buckets, decisions, and artifact hashes only. Missing sources are
recorded (not fatal); malformed sources are handled safely. Every projection passes
``find_forbidden_keys == []``.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.adr.common import find_forbidden_keys, hash_obj, make_id, sha
from codetrials.adr.reasons import TELEMETRY_SOURCES

SCHEMA_VERSION = "1.0"

# Where each source's telemetry lives under ``.codetrials`` (a ``latest/`` dir or a single file).
SOURCE_LOCATIONS: dict[str, str] = {
    "enterprise": "enterprise/latest",
    "gateway": "gateway/latest",
    "redteam": "redteam/latest",
    "skillchain": "skillchain/latest",
    "workgraph": "workgraph/latest",
    "agentops": "agentops/latest",
    "github": "enterprise/latest/github-events.json",
    "mcp": "enterprise/latest/mcp-inventory.json",
    "ci": "enterprise/latest/ci-events.json",
    "secrets": "enterprise/latest/secrets-provider.json",
    "pilot": "pilot/latest/pilot-telemetry.json",
    "runtime": "kernel/latest",
    "release": "release_assurance/latest",
    "incident": "incident/latest",
}

# Output artifact name for each source.
SOURCE_OUTPUT: dict[str, str] = {source: f"{source}-telemetry.json" for source in TELEMETRY_SOURCES}

# Public-safe key names (whitelist). Only these keys survive projection. Combined with the
# forbidden-key walker this makes every telemetry artifact category/hash-only.
_SAFE_KEYS: frozenset[str] = frozenset({
    "schema_version", "source", "present", "status", "count", "record_count",
    "agent_category", "agent_identity_hash", "session_hash", "session_id",
    "tool_category", "server_category", "integration_category",
    "credential_scope_category", "credential_scope", "permission_category", "permission",
    "data_label", "risk_bucket", "risk_domain", "detection_category", "detection_result",
    "incident_category", "response_category", "control_category", "control_result",
    "policy_decision", "gateway_decision", "audit_event_category", "reason_code", "reason_codes",
    "artifact_hash", "proof_signature", "signature", "redacted_summary", "confidence_bucket",
    "confidence", "attack_category", "bypass_category", "remediation_category",
    "attestation_status", "signature_status", "revocation_status", "scan_verdict",
    "advisory_category", "approval_state", "verification_state", "trust_bucket",
    "routing_category", "monitor_category", "event_category", "pr_bucket", "check_status",
    "coverage", "outcome", "verdict", "decision", "category", "categories", "bucket",
    "hash", "hashes", "kind", "id", "state", "label", "labels", "severity", "type",
    "public_safe_summary", "time_window_bucket", "task_category",
})

# Substrings that make a key safe (category/hash/decision/bucket/status/state families).
_SAFE_SUFFIXES: tuple[str, ...] = (
    "_category", "_categories", "_bucket", "_hash", "_hashes", "_decision", "_status",
    "_state", "_label", "_labels", "_scope", "_result", "_verdict", "_signature", "_count",
)


def _key_is_safe(key: str) -> bool:
    if key in _SAFE_KEYS:
        return True
    return any(key.endswith(suffix) for suffix in _SAFE_SUFFIXES)


def project_public(obj: object, *, depth: int = 0) -> object:
    """Recursively keep only whitelisted, public-safe keys/scalars.

    Dicts keep only safe keys; lists keep projected items; scalars are returned as-is (they carry no
    key, so a caller only reaches them under a safe key). Depth is bounded to avoid pathological
    nesting.
    """
    if depth > 8:
        return None
    if isinstance(obj, dict):
        raw = cast("dict[str, object]", obj)
        out: dict[str, object] = {}
        for key, value in raw.items():
            if not _key_is_safe(str(key)):
                continue
            projected = project_public(value, depth=depth + 1)
            if projected is not None or isinstance(value, (int, float, bool, str)):
                out[str(key)] = projected
        return out
    if isinstance(obj, list):
        items = cast("list[object]", obj)
        return [project_public(item, depth=depth + 1) for item in items[:200]]
    if isinstance(obj, (str, int, float, bool)):
        return obj
    return None


def _collect_values(obj: object, keys: tuple[str, ...], acc: set[str], *, depth: int = 0) -> None:
    if depth > 8:
        return
    if isinstance(obj, dict):
        raw = cast("dict[str, object]", obj)
        for key, value in raw.items():
            if str(key) in keys and isinstance(value, str):
                acc.add(value)
            elif str(key) in keys and isinstance(value, list):
                for item in cast("list[object]", value):
                    if isinstance(item, str):
                        acc.add(item)
            _collect_values(cast("object", value), keys, acc, depth=depth + 1)
    elif isinstance(obj, list):
        for item in cast("list[object]", obj):
            _collect_values(item, keys, acc, depth=depth + 1)


def extract_categories(obj: object) -> list[str]:
    acc: set[str] = set()
    _collect_values(obj, (
        "category", "attack_category", "detection_category", "control_category",
        "incident_category", "agent_category", "tool_category", "server_category",
        "integration_category", "audit_event_category", "advisory_category", "event_category",
    ), acc)
    return sorted(acc)


def extract_hashes(obj: object) -> list[str]:
    acc: set[str] = set()
    _collect_values(obj, (
        "artifact_hash", "session_hash", "agent_identity_hash", "hash", "proof_hash",
        "proof_signature", "signature",
    ), acc)
    return sorted(acc)


def _read_source(location: Path) -> tuple[str, object | None]:
    """Return (status, raw). status in {present, missing, malformed}."""
    if location.is_file():
        try:
            return "present", json.loads(location.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return "malformed", None
    if location.is_dir():
        merged: dict[str, object] = {}
        found = False
        for path in sorted(location.glob("*.json")):
            try:
                merged[path.stem] = json.loads(path.read_text(encoding="utf-8"))
                found = True
            except (OSError, json.JSONDecodeError):
                merged[path.stem] = {"status": "malformed"}
        if found:
            return "present", merged
        return "missing", None
    return "missing", None


def ingest_source(source: str, location: Path) -> dict[str, object]:
    """Ingest one telemetry source into a public-safe projection."""
    status, raw = _read_source(location)
    categories = extract_categories(raw) if raw is not None else []
    hashes = extract_hashes(raw) if raw is not None else []
    projected: object = project_public(raw) if raw is not None else {}
    record_count = len(cast("dict[str, object]", projected)) if isinstance(projected, dict) else 0
    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "source": source,
        "present": status == "present",
        "status": status,
        "categories": categories,
        "artifact_hashes": hashes[:64],
        "record_count": record_count,
        "projection": projected,
        "public_safe_summary": (
            f"{source}: {status}; {len(categories)} categories, {len(hashes)} hashes"),
    }
    # Belt-and-suspenders: never emit forbidden keys even if a source adds a novel safe-looking one.
    forbidden = find_forbidden_keys(result)
    if forbidden:
        result["projection"] = {}
        result["redaction_applied"] = True
    return result


def ingest_all(repo_root: Path, from_base: Path) -> dict[str, dict[str, object]]:
    """Ingest every known telemetry source under ``from_base`` (a ``.codetrials`` directory)."""
    out: dict[str, dict[str, object]] = {}
    for source in TELEMETRY_SOURCES:
        location = from_base / SOURCE_LOCATIONS[source]
        out[source] = ingest_source(source, location)
    return out


def source_id(source: str) -> str:
    return make_id("ctadrtel", sha(source)[:16])


def telemetry_hash(projection: dict[str, object]) -> str:
    return hash_obj(projection)
