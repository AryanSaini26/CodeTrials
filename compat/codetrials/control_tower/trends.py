"""Source-free posture trend and evidence-freshness tracker (Phase 9).

Tracks how posture, evidence freshness, proof freshness, and control health moved between snapshots.
Uses trend-category buckets only; missing history is handled honestly. No private data — trend
categories, buckets, and hashes only.
"""

from __future__ import annotations

from typing import cast

from codetrials.control_tower.common import find_forbidden_keys, hash_obj
from codetrials.control_tower.reasons import risk_rank

SCHEMA_VERSION = "1.0"


def _get(snapshot: object, key: str, default: str = "unknown") -> str:
    if isinstance(snapshot, dict):
        value = cast("dict[str, object]", snapshot).get(key)
        if value is not None:
            return str(value)
    return default


def build_trends(
    current: object,
    *,
    previous: object = None,
    controls_previous: object = None,
    controls_current: object = None,
) -> dict[str, object]:
    """Build source-free posture trends from the current snapshot and optional history."""
    cur = cast("dict[str, object]", current) if isinstance(current, dict) else {}
    if not cur.get("source_categories_present"):
        return _insufficient()

    categories: list[str] = []

    # Risk trend.
    if isinstance(previous, dict):
        before = _get(cast("dict[str, object]", previous), "overall_risk_bucket")
        after = _get(cur, "overall_risk_bucket")
        if risk_rank(after) > risk_rank(before):
            categories.append("risk_worsened")
        elif risk_rank(after) < risk_rank(before):
            categories.append("risk_improved")
        else:
            categories.append("risk_unchanged")
    else:
        categories.append("risk_unchanged")

    # Evidence freshness.
    freshness = _get(cur, "evidence_freshness_bucket")
    categories.append("evidence_stale" if freshness in ("stale", "expired", "missing")
                      else "evidence_fresh")

    # Proof freshness.
    proofs = cast("dict[str, object]", cur.get("proof_status_buckets", {}))
    if any(str(v) == "invalid" for v in proofs.values()):
        categories.append("proof_stale")
    else:
        categories.append("proof_fresh")

    # Control trend.
    categories.append(_control_trend(controls_previous, controls_current))

    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "current_snapshot_hash": _get(cur, "snapshot_hash"),
        "previous_snapshot_hash": _get(cast("object", previous), "snapshot_hash", "none"),
        "has_history": isinstance(previous, dict),
        "trend_categories": categories,
        "risk_direction": next(
            (c for c in categories if c.startswith("risk_")), "risk_unchanged"),
        "state": "control_tower_warn" if "risk_worsened" in categories else (
            "control_tower_healthy"),
        "reason_code": "CONTROL_TOWER_SNAPSHOT_READY",
    }
    result["artifact_hash"] = hash_obj(result)
    if find_forbidden_keys(result):
        result["reason_code"] = "CONTROL_TOWER_PRIVACY_VIOLATION"
    return result


def _control_trend(previous: object, current: object) -> str:
    if not isinstance(current, dict):
        return "control_stable"
    cur_fail = int(cast("int", cast("dict[str, object]", current).get("failing_count", 0) or 0))
    if not isinstance(previous, dict):
        return "control_degraded" if cur_fail else "control_stable"
    prev_fail = int(cast("int", cast("dict[str, object]", previous).get("failing_count", 0) or 0))
    if cur_fail > prev_fail:
        return "control_degraded"
    if cur_fail < prev_fail:
        return "control_recovered"
    return "control_stable"


def _insufficient() -> dict[str, object]:
    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "has_history": False,
        "trend_categories": [],
        "risk_direction": "risk_unchanged",
        "state": "control_tower_insufficient_evidence",
        "reason_code": "CONTROL_TOWER_SNAPSHOT_INVALID",
    }
    result["artifact_hash"] = hash_obj(result)
    return result


def validate_trends(trends: object) -> dict[str, object]:
    if not isinstance(trends, dict):
        return {"valid": False, "forbidden": [], "reason_code": "CONTROL_TOWER_SNAPSHOT_INVALID"}
    data = cast("dict[str, object]", trends)
    forbidden = find_forbidden_keys(data)
    structural = isinstance(data.get("trend_categories"), list)
    ok = structural and not forbidden
    return {
        "valid": ok,
        "forbidden": forbidden,
        "reason_code": (
            "CONTROL_TOWER_PRIVACY_VIOLATION" if forbidden else (
                "CONTROL_TOWER_SNAPSHOT_READY" if ok else "CONTROL_TOWER_SNAPSHOT_INVALID")),
    }


def explain_trends(trends: object) -> str:
    if not isinstance(trends, dict):
        return "Posture trends: unknown."
    data = cast("dict[str, object]", trends)
    cats = ", ".join(str(c) for c in cast("list[object]", data.get("trend_categories", []))) or (
        "none")
    return (
        f"Posture trends: {data.get('risk_direction', 'risk_unchanged')} [{cats}]. "
        "Trend categories and buckets only — no source, names, URLs, paths, or secrets."
    )
