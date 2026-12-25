"""Source-free triage prioritization engine (Phase 10).

Prioritizes what should be fixed first from drift, control validation, SLO status, and the snapshot.
Uses bucketed priority (never fake precision); missing evidence lowers confidence. Output is
source-free: priority items with priority/confidence buckets, affected-surface categories, and
reason codes only.
"""

from __future__ import annotations

from typing import cast

from codetrials.control_tower.common import find_forbidden_keys, hash_obj
from codetrials.control_tower.reasons import risk_rank, state_for_severity, worst_bucket

SCHEMA_VERSION = "1.0"

_PRIORITY_RANK = {"low": 1, "medium": 2, "high": 3, "critical": 4, "unknown": 0}


def _priority(rank: int) -> str:
    return {4: "critical", 3: "high", 2: "medium", 1: "low"}.get(rank, "unknown")


def _confidence(missing_evidence: bool) -> str:
    return "low" if missing_evidence else "high"


def prioritize(
    drift: object = None,
    controls: object = None,
    slo_status: object = None,
    snapshot: object = None,
) -> dict[str, object]:
    """Build a source-free triage plan from the prior Control Tower artifacts."""
    items: list[dict[str, object]] = []

    # Drift findings.
    drift_data = cast("dict[str, object]", drift) if isinstance(drift, dict) else {}
    for finding in cast("list[object]", drift_data.get("findings", [])):
        if isinstance(finding, dict):
            f = cast("dict[str, object]", finding)
            severity = str(f.get("drift_severity_bucket", "unknown"))
            items.append(_item(
                "drift", str(f.get("drift_category", "unknown_drift")), severity,
                surface="exposure", complexity="medium"))

    # Failing controls.
    controls_data = cast("dict[str, object]", controls) if isinstance(controls, dict) else {}
    for control in cast("list[object]", controls_data.get("controls", [])):
        if isinstance(control, dict):
            c = cast("dict[str, object]", control)
            status = str(c.get("control_status_bucket"))
            if status == "failing":
                items.append(_item(
                    "control", str(c.get("control_category", "unknown")), "high",
                    surface="control", complexity="medium"))
            elif status == "missing_evidence":
                items.append(_item(
                    "control", str(c.get("control_category", "unknown")), "medium",
                    surface="control", complexity="low", missing_evidence=True))

    # Breached SLOs.
    slo_data = cast("dict[str, object]", slo_status) if isinstance(slo_status, dict) else {}
    for slo in cast("list[object]", slo_data.get("slos", [])):
        if isinstance(slo, dict):
            s = cast("dict[str, object]", slo)
            if str(s.get("slo_status_bucket")) == "breached":
                items.append(_item(
                    "slo", str(s.get("slo_category", "unknown")), "critical",
                    surface="policy", complexity="high"))

    items.sort(key=lambda i: (
        -_PRIORITY_RANK.get(str(i["priority_bucket"]), 0), str(i["signal_category"])))

    worst = worst_bucket(tuple(str(i["priority_bucket"]) for i in items), default="low")
    snapshot_hash = (
        str(cast("dict[str, object]", snapshot).get("snapshot_hash", "unknown"))
        if isinstance(snapshot, dict) else "unknown")

    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "snapshot_hash": snapshot_hash,
        "item_count": len(items),
        "top_priority_bucket": worst,
        "items": items,
        "state": state_for_severity(worst) if items else "control_tower_healthy",
        "reason_code": "CONTROL_TOWER_TRIAGE_READY",
    }
    result["artifact_hash"] = hash_obj(result)
    if find_forbidden_keys(result):
        result["reason_code"] = "CONTROL_TOWER_PRIVACY_VIOLATION"
    return result


def _item(
    signal_type: str, signal_category: str, severity: str, *,
    surface: str, complexity: str, missing_evidence: bool = False,
) -> dict[str, object]:
    return {
        "signal_type": signal_type,
        "signal_category": signal_category,
        "priority_bucket": _priority(risk_rank(severity)) if severity != "unknown" else "medium",
        "confidence_bucket": _confidence(missing_evidence),
        "affected_surface_bucket": surface,
        "remediation_complexity_bucket": complexity,
        "reason_codes": ["CONTROL_TOWER_TRIAGE_READY"],
    }


def validate_triage(triage: object) -> dict[str, object]:
    if not isinstance(triage, dict):
        return {"valid": False, "forbidden": [], "reason_code": "CONTROL_TOWER_TRIAGE_READY"}
    data = cast("dict[str, object]", triage)
    forbidden = find_forbidden_keys(data)
    structural = isinstance(data.get("items"), list)
    ok = structural and not forbidden
    return {
        "valid": ok,
        "forbidden": forbidden,
        "reason_code": (
            "CONTROL_TOWER_PRIVACY_VIOLATION" if forbidden else "CONTROL_TOWER_TRIAGE_READY"),
    }


def explain_triage(triage: object) -> str:
    if not isinstance(triage, dict):
        return "Triage plan: unknown."
    data = cast("dict[str, object]", triage)
    return (
        f"Triage plan: {data.get('item_count', 0)} item(s), top priority "
        f"{data.get('top_priority_bucket', 'low')}. "
        "Bucketed priority and confidence only — no fake precision or private data."
    )
