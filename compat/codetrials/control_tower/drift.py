"""Source-free risk drift detector (Phase 6).

Compares two posture snapshots and reports what changed in agentic exposure posture — as drift
categories with severity buckets. It compares buckets and hashes only; it never diffs raw content. A
missing previous snapshot is handled as baseline creation. Output is source-free: drift categories,
severity buckets, and hashes only.
"""

from __future__ import annotations

from typing import cast

from codetrials.control_tower.common import find_forbidden_keys, hash_obj
from codetrials.control_tower.reasons import risk_rank, state_for_severity, worst_bucket

SCHEMA_VERSION = "1.0"

# snapshot risk dimension -> the drift categories a worsening implies.
_RISK_DIMENSIONS: dict[str, tuple[str, ...]] = {
    "exposure_bucket": ("new_unblocked_exposure_path", "new_blast_radius_increase"),
    "identity_risk_bucket": ("new_high_risk_agent", "new_stale_authorization"),
    "mcp_risk_bucket": ("new_untrusted_mcp_tool", "new_mcp_auth_regression"),
    "change_risk_bucket": ("new_agentic_change_without_proof", "new_scanner_evidence_missing"),
    "live_risk_bucket": ("new_github_ci_scope_expansion",),
    "trust_gap_bucket": ("new_trust_gap",),
}

# coverage dimension -> drift category when coverage is lost.
_COVERAGE_DIMENSIONS: dict[str, str] = {
    "gateway_control_bucket": "new_permission_expansion",
    "adr_detection_bucket": "new_adr_incident_category",
}


def _get(snapshot: dict[str, object], key: str, default: str = "unknown") -> str:
    value = snapshot.get(key)
    return str(value) if value is not None else default


def compare(previous: object, current: object) -> dict[str, object]:
    """Compare two snapshots and produce a source-free risk-drift artifact."""
    cur = cast("dict[str, object]", current) if isinstance(current, dict) else {}
    if not cur:
        return _invalid()
    prev = cast("dict[str, object]", previous) if isinstance(previous, dict) else None
    if prev is None:
        return _baseline(cur)

    findings: list[dict[str, object]] = []

    for dimension, categories in _RISK_DIMENSIONS.items():
        before, after = _get(prev, dimension), _get(cur, dimension)
        if risk_rank(after) > risk_rank(before):
            for category in categories:
                findings.append({
                    "drift_category": category,
                    "drift_severity_bucket": after,
                    "from_bucket": before,
                    "to_bucket": after,
                })

    for dimension, category in _COVERAGE_DIMENSIONS.items():
        before, after = _get(prev, dimension), _get(cur, dimension)
        if before in ("full", "broad") and after == "none":
            findings.append({
                "drift_category": category, "drift_severity_bucket": "high",
                "from_bucket": before, "to_bucket": after})

    findings.extend(_proof_drift(prev, cur))

    # Newly missing sources.
    prev_present = set(cast("list[object]", prev.get("source_categories_present", [])))
    cur_present = set(cast("list[object]", cur.get("source_categories_present", [])))
    newly_missing = sorted(str(s) for s in prev_present - cur_present)
    for _source in newly_missing:
        findings.append({
            "drift_category": "new_scanner_evidence_missing", "drift_severity_bucket": "medium",
            "from_bucket": "present", "to_bucket": "missing"})

    findings.sort(
        key=lambda f: (-risk_rank(str(f["drift_severity_bucket"])), str(f["drift_category"])))
    worst = worst_bucket(
        tuple(str(f["drift_severity_bucket"]) for f in findings), default="none")

    reason_codes = ["CONTROL_TOWER_DRIFT_READY"]
    if worst == "critical":
        reason_codes.append("CONTROL_TOWER_DRIFT_CRITICAL")

    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "previous_snapshot_hash": _get(prev, "snapshot_hash"),
        "current_snapshot_hash": _get(cur, "snapshot_hash"),
        "baseline": False,
        "drift_count": len(findings),
        "worst_drift_severity_bucket": worst,
        "findings": findings,
        "reason_codes": reason_codes,
        "state": state_for_severity(worst) if findings else "control_tower_healthy",
        "reason_code": "CONTROL_TOWER_DRIFT_CRITICAL" if worst == "critical" else (
            "CONTROL_TOWER_DRIFT_READY"),
    }
    result["delta_hash"] = hash_obj(result)
    result["artifact_hash"] = result["delta_hash"]
    if find_forbidden_keys(result):
        result["reason_code"] = "CONTROL_TOWER_PRIVACY_VIOLATION"
    return result


def _proof_drift(prev: dict[str, object], cur: dict[str, object]) -> list[dict[str, object]]:
    prev_proofs = cast("dict[str, object]", prev.get("proof_status_buckets", {}))
    cur_proofs = cast("dict[str, object]", cur.get("proof_status_buckets", {}))
    findings: list[dict[str, object]] = []
    for source, status in cur_proofs.items():
        before = str(prev_proofs.get(source, "unknown"))
        if str(status) == "invalid" and before != "invalid":
            findings.append({
                "drift_category": "new_proof_failure", "drift_severity_bucket": "critical",
                "from_bucket": before, "to_bucket": "invalid"})
    return findings


def _baseline(cur: dict[str, object]) -> dict[str, object]:
    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "previous_snapshot_hash": "none",
        "current_snapshot_hash": _get(cur, "snapshot_hash"),
        "baseline": True,
        "drift_count": 0,
        "worst_drift_severity_bucket": "none",
        "findings": [],
        "reason_codes": ["CONTROL_TOWER_DRIFT_READY"],
        "state": "control_tower_healthy",
        "reason_code": "CONTROL_TOWER_DRIFT_READY",
    }
    result["delta_hash"] = hash_obj(result)
    result["artifact_hash"] = result["delta_hash"]
    return result


def _invalid() -> dict[str, object]:
    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "baseline": False,
        "drift_count": 0,
        "worst_drift_severity_bucket": "unknown",
        "findings": [],
        "reason_codes": ["CONTROL_TOWER_SNAPSHOT_INVALID"],
        "state": "control_tower_insufficient_evidence",
        "reason_code": "CONTROL_TOWER_SNAPSHOT_INVALID",
    }
    result["artifact_hash"] = hash_obj(result)
    return result


def validate_drift(drift: object) -> dict[str, object]:
    if not isinstance(drift, dict):
        return {"valid": False, "forbidden": [], "reason_code": "CONTROL_TOWER_SNAPSHOT_INVALID"}
    data = cast("dict[str, object]", drift)
    forbidden = find_forbidden_keys(data)
    structural = isinstance(data.get("findings"), list)
    ok = structural and not forbidden
    return {
        "valid": ok,
        "forbidden": forbidden,
        "reason_code": (
            "CONTROL_TOWER_PRIVACY_VIOLATION" if forbidden else (
                "CONTROL_TOWER_DRIFT_READY" if ok else "CONTROL_TOWER_SNAPSHOT_INVALID")),
    }


def explain_drift(drift: object) -> str:
    if not isinstance(drift, dict):
        return "Risk drift: unknown."
    data = cast("dict[str, object]", drift)
    if data.get("baseline"):
        return "Risk drift: baseline snapshot recorded — no previous snapshot to compare against."
    return (
        f"Risk drift: {data.get('drift_count', 0)} finding(s), worst severity "
        f"{data.get('worst_drift_severity_bucket', 'none')}. "
        "Drift categories and severity buckets only — no source, names, URLs, paths, or secrets."
    )
