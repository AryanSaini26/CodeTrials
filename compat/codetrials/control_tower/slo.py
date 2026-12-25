"""Source-free policy SLO engine (Phase 8).

Evaluates agentic policy health objectives against the posture snapshot, drift, and controls. Each
SLO reports a status bucket (met/at_risk/breached/missing_evidence/unknown) and links to the
evidence hashes and reason codes. States use buckets only — never fake exact percentages.
"""

from __future__ import annotations

from typing import cast

import yaml

from codetrials.control_tower.common import find_forbidden_keys, hash_obj
from codetrials.control_tower.reasons import POLICY_SLOS

SCHEMA_VERSION = "1.0"


def default_template() -> str:
    """Return a source-free policy-SLO template YAML."""
    lines = [
        "# CodeTrials Control Tower policy SLOs (source-free)",
        f'version: "{SCHEMA_VERSION}"',
        "slos:",
    ]
    lines.extend(f"  - {slo}" for slo in POLICY_SLOS)
    return "\n".join(lines) + "\n"


def validate_slo_policy(text: str) -> tuple[bool, list[str]]:
    errors: list[str] = []
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError as error:
        return False, [f"invalid yaml: {error}"]
    if not isinstance(raw, dict):
        return False, ["policy is not a mapping"]
    data = cast("dict[str, object]", raw)
    if str(data.get("version")) != SCHEMA_VERSION:
        errors.append(f"version must be {SCHEMA_VERSION}")
    slos = data.get("slos")
    if not isinstance(slos, list) or not slos:
        errors.append("slos must be a non-empty list")
    else:
        for slo in cast("list[object]", slos):
            if str(slo) not in POLICY_SLOS:
                errors.append(f"unknown slo: {slo}")
    return (not errors), errors


# SLO -> the snapshot risk-bucket key that drives at_risk/breached (breached when critical).
_SLO_RISK_KEY: dict[str, str] = {
    "no_critical_unblocked_exposure_paths": "exposure_bucket",
    "no_stale_high_risk_authorization": "identity_risk_bucket",
    "no_untrusted_mcp_network_tool": "mcp_risk_bucket",
    "no_agentic_pr_without_proof": "change_risk_bucket",
    "no_failed_scanner_promoted_to_approve": "change_risk_bucket",
    "no_expired_authorization_with_write_access": "identity_risk_bucket",
    "no_missing_gateway_policy_for_sensitive_tool": "mcp_risk_bucket",
    "no_critical_adr_without_response_plan": "adr_detection_bucket",
}

_SLO_SOURCE: dict[str, str] = {
    "no_critical_unblocked_exposure_paths": "exposure",
    "no_stale_high_risk_authorization": "identity",
    "no_untrusted_mcp_network_tool": "mcp_trust",
    "no_agentic_pr_without_proof": "change",
    "no_failed_scanner_promoted_to_approve": "change",
    "no_expired_authorization_with_write_access": "identity",
    "no_missing_gateway_policy_for_sensitive_tool": "gateway",
    "no_proof_older_than_freshness_bucket": "exposure",
    "no_critical_adr_without_response_plan": "adr",
    "all_public_artifacts_source_free": "codetrials",
}


def _slo_status(slo: str, snapshot: dict[str, object]) -> str:
    if slo == "all_public_artifacts_source_free":
        return "met"  # enforced structurally by the source-free guards
    present = set(cast("list[object]", snapshot.get("source_categories_present", [])))
    source = _SLO_SOURCE.get(slo, "")
    if source and source != "codetrials" and source not in present:
        return "missing_evidence"

    if slo == "no_proof_older_than_freshness_bucket":
        freshness = str(snapshot.get("evidence_freshness_bucket", "unknown"))
        if freshness in ("expired", "missing"):
            return "breached"
        if freshness == "stale":
            return "at_risk"
        return "met"
    if slo == "no_critical_adr_without_response_plan":
        return "met" if str(snapshot.get("adr_detection_bucket")) == "full" else "at_risk"

    risk = str(snapshot.get(_SLO_RISK_KEY.get(slo, ""), "unknown"))
    if risk == "critical":
        return "breached"
    if risk == "high":
        return "at_risk"
    if risk in ("low", "medium"):
        return "met"
    return "unknown"


def evaluate_slos(snapshot: object, *, policy: list[str] | None = None) -> dict[str, object]:
    """Evaluate policy SLOs against a posture snapshot."""
    snap = cast("dict[str, object]", snapshot) if isinstance(snapshot, dict) else {}
    if not snap.get("source_categories_present"):
        return _insufficient()
    slos = [s for s in (policy or POLICY_SLOS) if s in POLICY_SLOS]
    artifact_hashes = cast("dict[str, object]", snap.get("artifact_hashes", {}))

    results: list[dict[str, object]] = []
    breached = at_risk = met = 0
    for slo in slos:
        status = _slo_status(slo, snap)
        if status == "breached":
            breached += 1
        elif status == "at_risk":
            at_risk += 1
        elif status == "met":
            met += 1
        source = _SLO_SOURCE.get(slo, "codetrials")
        results.append({
            "slo_category": slo,
            "slo_status_bucket": status,
            "evidence_hash": str(artifact_hashes.get(source, "unknown")),
            "reason_codes": (
                ["CONTROL_TOWER_SLO_BREACHED"] if status == "breached"
                else ["CONTROL_TOWER_SLO_READY"]),
        })

    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "snapshot_hash": str(snap.get("snapshot_hash", "unknown")),
        "slo_count": len(results),
        "met_count": met,
        "at_risk_count": at_risk,
        "breached_count": breached,
        "slos": results,
        "state": "control_tower_action_required" if breached else (
            "control_tower_warn" if at_risk else "control_tower_healthy"),
        "reason_code": "CONTROL_TOWER_SLO_BREACHED" if breached else "CONTROL_TOWER_SLO_READY",
    }
    result["artifact_hash"] = hash_obj(result)
    if find_forbidden_keys(result):
        result["reason_code"] = "CONTROL_TOWER_PRIVACY_VIOLATION"
    return result


def _insufficient() -> dict[str, object]:
    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "slo_count": 0,
        "slos": [],
        "state": "control_tower_insufficient_evidence",
        "reason_code": "CONTROL_TOWER_SNAPSHOT_INVALID",
    }
    result["artifact_hash"] = hash_obj(result)
    return result


def worst_slo_bucket(slo_status: object) -> str:
    if not isinstance(slo_status, dict):
        return "unknown"
    data = cast("dict[str, object]", slo_status)
    if int(cast("int", data.get("breached_count", 0) or 0)) > 0:
        return "critical"
    if int(cast("int", data.get("at_risk_count", 0) or 0)) > 0:
        return "high"
    return "low"


def explain_slos(slo_status: object) -> str:
    if not isinstance(slo_status, dict):
        return "Policy SLOs: unknown."
    data = cast("dict[str, object]", slo_status)
    return (
        f"Policy SLOs: {data.get('met_count', 0)} met, {data.get('at_risk_count', 0)} at risk, "
        f"{data.get('breached_count', 0)} breached. "
        "SLO categories and status buckets only — never fake exact percentages or private data."
    )
