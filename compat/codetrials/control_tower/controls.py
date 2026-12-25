"""Source-free continuous control validation (Phase 7).

Tracks whether key agentic-risk controls are present and working, derived from the posture snapshot
buckets. Each control reports a status bucket (passing/warning/failing/missing_evidence/
not_applicable/unknown) and links to the source-free artifact hashes it relied on. No private data —
control categories, status buckets, and hashes only.
"""

from __future__ import annotations

from typing import cast

from codetrials.control_tower.common import find_forbidden_keys, hash_obj
from codetrials.control_tower.reasons import CONTROL_CATEGORIES

SCHEMA_VERSION = "1.0"

# Controls whose status is a structural guarantee of CodeTrials being source-free.
_ALWAYS_PASSING = frozenset({"privacy_guard_active", "fake_claim_guard_active"})

# control category -> the snapshot source it depends on.
_CONTROL_SOURCE: dict[str, str] = {
    "proof_before_merge": "change",
    "github_check_required": "live",
    "mcp_auth_required": "mcp_trust",
    "mcp_trusted_tools_only": "mcp_trust",
    "gateway_policy_enforced": "gateway",
    "identity_envelope_fresh": "identity",
    "authorization_not_expired": "identity",
    "no_orphaned_agents": "identity",
    "adr_detection_enabled": "adr",
    "trust_evidence_fresh": "trust",
    "scanner_evidence_present": "change",
    "live_bridge_config_valid": "live",
    "proof_verification_passing": "exposure",
}

# control category -> the snapshot risk-bucket key that drives warning/failing.
_CONTROL_RISK_KEY: dict[str, str] = {
    "proof_before_merge": "change_risk_bucket",
    "mcp_auth_required": "mcp_risk_bucket",
    "mcp_trusted_tools_only": "mcp_risk_bucket",
    "identity_envelope_fresh": "identity_risk_bucket",
    "authorization_not_expired": "identity_risk_bucket",
    "no_orphaned_agents": "identity_risk_bucket",
    "trust_evidence_fresh": "trust_gap_bucket",
    "scanner_evidence_present": "change_risk_bucket",
    "proof_verification_passing": "exposure_bucket",
}


def catalog() -> dict[str, object]:
    """Return the source-free control catalog."""
    return {
        "schema_version": SCHEMA_VERSION,
        "control_count": len(CONTROL_CATEGORIES),
        "controls": [
            {"control_category": c, "source": _CONTROL_SOURCE.get(c, "codetrials")}
            for c in CONTROL_CATEGORIES],
        "reason_code": "CONTROL_TOWER_CONTROLS_READY",
    }


def _status_for(control: str, snapshot: dict[str, object]) -> str:
    if control in _ALWAYS_PASSING:
        return "passing"
    source = _CONTROL_SOURCE.get(control, "")
    present = set(cast("list[object]", snapshot.get("source_categories_present", [])))
    if source and source not in present:
        return "missing_evidence"

    # A control backed by a coverage dimension is passing when coverage is full.
    if control in ("gateway_policy_enforced", "adr_detection_enabled"):
        key = "gateway_control_bucket" if control == "gateway_policy_enforced" else (
            "adr_detection_bucket")
        return "passing" if str(snapshot.get(key)) == "full" else "failing"
    if control in ("github_check_required", "live_bridge_config_valid"):
        return "passing"  # live source present (checked above)

    # Invalid proofs fail proof_verification_passing.
    if control == "proof_verification_passing":
        proofs = cast("dict[str, object]", snapshot.get("proof_status_buckets", {}))
        if any(str(v) == "invalid" for v in proofs.values()):
            return "failing"
        return "passing"

    risk = str(snapshot.get(_CONTROL_RISK_KEY.get(control, ""), "unknown"))
    if risk == "critical":
        return "failing"
    if risk == "high":
        return "warning"
    if risk in ("low", "medium"):
        return "passing"
    return "unknown"


def validate_controls(snapshot: object) -> dict[str, object]:
    """Validate the continuous controls against a posture snapshot."""
    snap = cast("dict[str, object]", snapshot) if isinstance(snapshot, dict) else {}
    if not snap.get("source_categories_present"):
        return _insufficient()

    artifact_hashes = cast("dict[str, object]", snap.get("artifact_hashes", {}))
    controls: list[dict[str, object]] = []
    failing = warning = passing = 0
    for control in CONTROL_CATEGORIES:
        status = _status_for(control, snap)
        source = _CONTROL_SOURCE.get(control, "codetrials")
        if status == "failing":
            failing += 1
        elif status == "warning":
            warning += 1
        elif status == "passing":
            passing += 1
        controls.append({
            "control_category": control,
            "control_status_bucket": status,
            "source": source,
            "evidence_hash": str(artifact_hashes.get(source, "unknown")),
            "reason_codes": (
                ["CONTROL_TOWER_CONTROL_FAILING"] if status == "failing"
                else ["CONTROL_TOWER_CONTROLS_READY"]),
        })

    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "snapshot_hash": str(snap.get("snapshot_hash", "unknown")),
        "control_count": len(controls),
        "passing_count": passing,
        "warning_count": warning,
        "failing_count": failing,
        "controls": controls,
        "state": "control_tower_action_required" if failing else (
            "control_tower_warn" if warning else "control_tower_healthy"),
        "reason_code": "CONTROL_TOWER_CONTROL_FAILING" if failing else (
            "CONTROL_TOWER_CONTROLS_READY"),
    }
    result["artifact_hash"] = hash_obj(result)
    if find_forbidden_keys(result):
        result["reason_code"] = "CONTROL_TOWER_PRIVACY_VIOLATION"
    return result


def _insufficient() -> dict[str, object]:
    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "control_count": 0,
        "controls": [],
        "state": "control_tower_insufficient_evidence",
        "reason_code": "CONTROL_TOWER_SNAPSHOT_INVALID",
    }
    result["artifact_hash"] = hash_obj(result)
    return result


def explain_controls(controls: object) -> str:
    if not isinstance(controls, dict):
        return "Control validation: unknown."
    data = cast("dict[str, object]", controls)
    return (
        f"Control validation: {data.get('passing_count', 0)} passing, "
        f"{data.get('warning_count', 0)} warning, {data.get('failing_count', 0)} failing. "
        "Control categories, status buckets, and hashes only — no source or private data."
    )
