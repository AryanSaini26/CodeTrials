"""Co-active agent change risk (Phase 6).

Analyzes risk from overlapping agent-authored changes — same-agent and cross-agent overlap,
dependency/CI conflicts, review collisions, and merge-order risk — as buckets. No raw diffs, file
paths, branch names, repo names, or code are stored.
"""

from __future__ import annotations

from typing import cast

from codetrials.change.common import find_forbidden_keys, hash_obj
from codetrials.change.reasons import CONFLICT_DIMENSIONS, RISK_BUCKETS, worst_risk_bucket

SCHEMA_VERSION = "1.0"


def _bucket(value: object) -> str:
    if isinstance(value, bool):
        return "high" if value else "low"
    if isinstance(value, int):
        if value <= 0:
            return "low"
        if value == 1:
            return "medium"
        if value <= 3:
            return "high"
        return "critical"
    text = str(value).lower()
    if text in ("none", "no"):
        return "low"
    return text if text in RISK_BUCKETS else "unknown"


def analyze_conflicts(fixture: object = None) -> dict[str, object]:
    """Analyze co-active agent change risk from a fixture (or an empty/no-conflict baseline)."""
    data = cast("dict[str, object]", fixture) if isinstance(fixture, dict) else {}
    present = bool(data.get("coactive_changes_present", bool(data.get("coactive_changes", 0))))

    dimensions: dict[str, str] = {}
    for dim in CONFLICT_DIMENSIONS:
        dimensions[f"{dim}_bucket"] = _bucket(data.get(dim, "low"))

    worst = worst_risk_bucket(tuple(dimensions.values()), default="low")
    # Uncertainty is high when co-active changes exist but signals are unknown.
    unknowns = sum(1 for v in dimensions.values() if v == "unknown")
    uncertainty = "high" if unknowns >= 3 else "medium" if unknowns >= 1 else "low"

    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "coactive_changes_present": present,
        **dimensions,
        "overall_conflict_risk_bucket": worst if present else "low",
        "uncertainty_bucket": uncertainty,
        "state": "change_requires_review",
        "reason_code": "CHANGE_CONFLICT_RISK_READY",
    }
    result["artifact_hash"] = hash_obj(result)
    if find_forbidden_keys(result):
        result["reason_code"] = "CHANGE_PRIVACY_VIOLATION"
    return result


def explain_conflicts(result: object) -> str:
    if not isinstance(result, dict):
        return "Co-active change risk: unknown."
    data = cast("dict[str, object]", result)
    if not data.get("coactive_changes_present"):
        return "Co-active change risk: no overlapping agent changes detected (low risk)."
    return (
        f"Co-active change risk: present, overall "
        f"{data.get('overall_conflict_risk_bucket', 'unknown')} "
        f"(same-agent {data.get('same_agent_overlap_bucket', 'unknown')}, cross-agent "
        f"{data.get('cross_agent_overlap_bucket', 'unknown')}, dependency "
        f"{data.get('dependency_conflict_bucket', 'unknown')}, CI "
        f"{data.get('ci_conflict_bucket', 'unknown')}). Buckets only — no diffs or branch names."
    )
