"""Trust evidence freshness engine (Phase 4).

Recomputes fresh/current/stale/unknown buckets for indexed evidence against a freshness policy.
Stale evidence produces a ``TRUST_EVIDENCE_STALE`` reason code. Deterministic: the caller may inject
``now`` for tests.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import cast

import yaml

from codetrials.trust.common import hash_obj, make_id

SCHEMA_VERSION = "1.0"

# Default freshness windows in days, keyed by the policy's semantic evidence types.
DEFAULT_WINDOWS: dict[str, int] = {
    "gateway_evaluation": 30,
    "adr_detection_run": 7,
    "redteam_validation": 30,
    "skillchain_scan": 30,
    "audit_log_verification": 7,
    "proof_verification": 30,
    "policy_review": 90,
}

_DURATION = re.compile(r"^\s*(\d+)\s*([dwmy])\s*$")
_UNIT_DAYS = {"d": 1, "w": 7, "m": 30, "y": 365}


def parse_duration(value: str) -> int | None:
    match = _DURATION.match(value.lower())
    if not match:
        return None
    return int(match.group(1)) * _UNIT_DAYS[match.group(2)]


def parse_policy(text: str) -> dict[str, int]:
    """Parse a freshness policy YAML into a windows dict (days), falling back to defaults."""
    windows = dict(DEFAULT_WINDOWS)
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError:
        return windows
    if isinstance(raw, dict):
        policy_windows = cast("dict[str, object]", raw).get("freshness_windows")
        if isinstance(policy_windows, dict):
            for key, value in cast("dict[str, object]", policy_windows).items():
                if isinstance(value, str):
                    days = parse_duration(value)
                    if days is not None:
                        windows[str(key)] = days
    return windows


def validate_policy(text: str) -> tuple[bool, list[str]]:
    errors: list[str] = []
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError as error:
        return False, [f"invalid yaml: {error}"]
    if not isinstance(raw, dict):
        return False, ["policy is not a mapping"]
    data = cast("dict[str, object]", raw)
    windows = data.get("freshness_windows")
    if not isinstance(windows, dict):
        errors.append("missing freshness_windows mapping")
    else:
        for key, value in cast("dict[str, object]", windows).items():
            if not isinstance(value, str) or parse_duration(value) is None:
                errors.append(f"invalid duration for {key}: {value!r}")
    return (not errors), errors


def _window_for(entry: dict[str, object], windows: dict[str, int]) -> int:
    source = str(entry.get("source_system"))
    category = str(entry.get("evidence_category"))
    source_key = {
        "redteam": "redteam_validation",
        "skillchain": "skillchain_scan",
        "gateway": "gateway_evaluation",
        "adr": "adr_detection_run",
    }.get(source)
    category_key = {
        "proof": "proof_verification",
        "audit_log": "audit_log_verification",
        "policy": "policy_review",
        "incident": "adr_detection_run",
        "readiness": "proof_verification",
        "report": "proof_verification",
        "telemetry": "adr_detection_run",
    }.get(category, "proof_verification")
    key = source_key or category_key
    return windows.get(key, windows.get(category_key, 30))


def _bucket(created_at: str, *, now: datetime, window_days: int) -> str:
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


def compute_freshness(
    index: dict[str, object],
    windows: dict[str, int] | None = None,
    *,
    now: datetime | None = None,
) -> dict[str, object]:
    """Recompute freshness buckets for every evidence entry."""
    windows = windows or dict(DEFAULT_WINDOWS)
    now = now or datetime.now(UTC)
    entries = cast("list[dict[str, object]]", index.get("entries", []) or [])
    results: list[dict[str, object]] = []
    counts: dict[str, int] = {"fresh": 0, "current": 0, "stale": 0, "unknown": 0}
    stale_ids: list[str] = []
    for entry in entries:
        window_days = _window_for(entry, windows)
        bucket = _bucket(str(entry.get("created_at", "")), now=now, window_days=window_days)
        counts[bucket] = counts.get(bucket, 0) + 1
        if bucket == "stale":
            stale_ids.append(str(entry.get("evidence_id")))
        results.append({
            "evidence_id": entry.get("evidence_id"),
            "source_system": entry.get("source_system"),
            "evidence_category": entry.get("evidence_category"),
            "window_days": window_days,
            "freshness_bucket": bucket,
        })
    overall = "fresh"
    if counts["stale"]:
        overall = "stale"
    elif counts["unknown"] and not (counts["fresh"] or counts["current"]):
        overall = "unknown"
    elif counts["current"]:
        overall = "current"
    report: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "trust_evidence_freshness",
        "overall_bucket": overall,
        "counts": counts,
        "results": results,
        "stale_evidence_ids": stale_ids,
        "reason_codes": ["TRUST_EVIDENCE_STALE"] if stale_ids else [],
    }
    report["freshness_hash"] = hash_obj(results)
    report["freshness_id"] = make_id("cttrustfresh", report["freshness_hash"])
    return report


def explain_freshness(report: dict[str, object]) -> dict[str, object]:
    return {
        "overall_bucket": report.get("overall_bucket"),
        "counts": report.get("counts"),
        "stale_count": len(cast("list[object]", report.get("stale_evidence_ids", []) or [])),
    }
