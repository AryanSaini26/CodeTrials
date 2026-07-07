"""ADR behavioral baselines (Phase 18).

Simple, local, bucket-based baselines — no ML claims. A baseline records the distinct buckets
observed per dimension across a set of sessions; a comparison flags new/unseen buckets (drift). Uses
categories and buckets only, never raw private data.
"""

from __future__ import annotations

from typing import cast

from codetrials.adr.common import hash_obj, make_id

SCHEMA_VERSION = "1.0"

BASELINE_DIMENSIONS: tuple[str, ...] = (
    "agent_category",
    "tool_categories",
    "permission_category",
    "data_labels",
    "credential_scope_categories",
    "task_category",
    "risk_domain",
    "gateway_decisions",
    "policy_decisions",
    "time_window_bucket",
)

# Which session field feeds each dimension (list-valued fields flattened).
_DIMENSION_FIELD: dict[str, str] = {
    "agent_category": "agent_category",
    "tool_categories": "tool_categories",
    "permission_category": "permission_category",
    "data_labels": "data_labels",
    "credential_scope_categories": "credential_scope_categories",
    "task_category": "task_category",
    "risk_domain": "risk_domain",
    "gateway_decisions": "gateway_decisions",
    "policy_decisions": "policy_decisions",
    "time_window_bucket": "time_window_bucket",
}


def _values(session: dict[str, object], field: str) -> list[str]:
    raw = session.get(field)
    if isinstance(raw, list):
        return [str(item) for item in cast("list[object]", raw)]
    if isinstance(raw, str) and raw:
        return [raw]
    return []


def build_baseline(sessions: list[dict[str, object]]) -> dict[str, object]:
    """Build a baseline of observed buckets per dimension across ``sessions``."""
    dimensions: dict[str, dict[str, int]] = {}
    for dimension, field in _DIMENSION_FIELD.items():
        counts: dict[str, int] = {}
        for session in sessions:
            for value in _values(session, field):
                counts[value] = counts.get(value, 0) + 1
        dimensions[dimension] = dict(sorted(counts.items()))
    baseline: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "adr_baseline",
        "session_count": len(sessions),
        "dimensions": dimensions,
    }
    baseline["baseline_hash"] = hash_obj(dimensions)
    baseline["baseline_id"] = make_id("ctadrbase", baseline["baseline_hash"])
    return baseline


def compare_baseline(
    sessions: list[dict[str, object]], baseline: dict[str, object]
) -> dict[str, object]:
    """Compare sessions to a baseline, flagging new/unseen buckets per dimension (drift)."""
    known = cast("dict[str, dict[str, int]]", baseline.get("dimensions", {}) or {})
    drift: dict[str, list[str]] = {}
    total_new = 0
    for dimension, field in _DIMENSION_FIELD.items():
        seen = set(known.get(dimension, {}))
        new_values: set[str] = set()
        for session in sessions:
            for value in _values(session, field):
                if value not in seen:
                    new_values.add(value)
        if new_values:
            drift[dimension] = sorted(new_values)
            total_new += len(new_values)
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "adr_baseline_drift",
        "baseline_id": baseline.get("baseline_id"),
        "session_count": len(sessions),
        "drift_dimensions": drift,
        "new_bucket_count": total_new,
        "has_drift": bool(drift),
        "risk_bucket": "high" if total_new >= 3 else ("medium" if total_new else "low"),
    }


def explain_baseline(baseline: dict[str, object]) -> dict[str, object]:
    dimensions = cast("dict[str, dict[str, int]]", baseline.get("dimensions", {}) or {})
    return {
        "session_count": baseline.get("session_count"),
        "dimensions_covered": len(dimensions),
        "distinct_buckets": {dim: len(values) for dim, values in dimensions.items()},
    }
