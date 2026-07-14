"""Source-free posture snapshot model (Phase 4).

Composes the snapshot source adapters into a single source-free posture snapshot: which source
systems are present/missing, their risk/status buckets, proof-status buckets, control/detection
coverage buckets, and an overall snapshot hash. Missing optional systems become warnings; missing
all sources fails clearly. No private fields — buckets, hashes, and reason codes only.
"""

from __future__ import annotations

from typing import cast

from codetrials.control_tower.adapters import collect
from codetrials.control_tower.common import find_forbidden_keys, hash_obj, make_id
from codetrials.control_tower.reasons import worst_bucket

SCHEMA_VERSION = "1.0"


def _bucket(summaries: dict[str, dict[str, object]], system: str) -> str:
    summary = summaries.get(system, {})
    if summary.get("present"):
        return str(summary.get("risk_bucket", "unknown"))
    return "unknown"


def _coverage(summaries: dict[str, dict[str, object]], system: str) -> str:
    """Control/detection coverage: present -> full, absent -> none."""
    summary = summaries.get(system, {})
    return "full" if summary.get("present") else "none"


def build_snapshot(
    summaries: dict[str, dict[str, object]], *, period: str = "adhoc", label: str = "local_demo",
) -> dict[str, object]:
    """Build a source-free posture snapshot from a source -> summary mapping."""
    present = sorted(s for s, v in summaries.items() if v.get("present"))
    missing = sorted(s for s, v in summaries.items() if not v.get("present"))

    artifact_hashes = {
        s: str(v.get("artifact_hash", "unknown"))
        for s, v in summaries.items() if v.get("present")}
    proof_status_buckets = {
        s: str(v.get("proof_status_bucket", "unknown"))
        for s, v in summaries.items()
        if v.get("present") and str(v.get("proof_status_bucket", "unknown")) != "unknown"}

    invalid_proofs = [s for s, b in proof_status_buckets.items() if b == "invalid"]
    evidence_freshness = "fresh" if present else "missing"

    snapshot: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "snapshot_period_bucket": period,
        "source_categories_present": present,
        "source_categories_missing": missing,
        "artifact_hashes": artifact_hashes,
        "proof_status_buckets": proof_status_buckets,
        "exposure_bucket": _bucket(summaries, "exposure"),
        "identity_risk_bucket": _bucket(summaries, "identity"),
        "mcp_risk_bucket": _bucket(summaries, "mcp_trust"),
        "change_risk_bucket": _bucket(summaries, "change"),
        "live_risk_bucket": _bucket(summaries, "live"),
        "gateway_control_bucket": _coverage(summaries, "gateway"),
        "adr_detection_bucket": _coverage(summaries, "adr"),
        "trust_gap_bucket": _bucket(summaries, "trust"),
        "evidence_freshness_bucket": evidence_freshness,
        "overall_risk_bucket": worst_bucket(
            tuple(_bucket(summaries, s) for s in (
                "exposure", "identity", "mcp_trust", "change", "live", "trust")),
            default="low" if present else "unknown"),
        "invalid_proof_sources": sorted(invalid_proofs),
        "state": "control_tower_healthy" if present else "control_tower_insufficient_evidence",
        "reason_code": "CONTROL_TOWER_SNAPSHOT_READY" if present else (
            "CONTROL_TOWER_SNAPSHOT_INVALID"),
    }
    snapshot["snapshot_hash"] = hash_obj({
        k: v for k, v in snapshot.items() if k not in ("state", "reason_code")})
    snapshot["snapshot_id"] = make_id("ctsnap", str(snapshot["snapshot_hash"]))
    snapshot["artifact_hash"] = hash_obj(snapshot)
    if find_forbidden_keys(snapshot):
        snapshot["reason_code"] = "CONTROL_TOWER_PRIVACY_VIOLATION"
    return snapshot


def build_from_repo(
    repo_root: object, *, period: str = "adhoc", label: str = "local_demo",
) -> dict[str, object]:
    """Build a posture snapshot from available source-free artifacts in a repo."""
    return build_snapshot(collect(repo_root), period=period, label=label)


def validate_snapshot(snapshot: object) -> dict[str, object]:
    if not isinstance(snapshot, dict):
        return {"valid": False, "forbidden": [], "state": "control_tower_insufficient_evidence",
                "reason_code": "CONTROL_TOWER_SNAPSHOT_INVALID"}
    data = cast("dict[str, object]", snapshot)
    forbidden = find_forbidden_keys(data)
    structural = (
        isinstance(data.get("source_categories_present"), list)
        and "snapshot_hash" in data)
    has_sources = bool(cast("list[object]", data.get("source_categories_present", [])))
    ok = structural and has_sources and not forbidden
    return {
        "valid": ok,
        "forbidden": forbidden,
        "state": "control_tower_healthy" if ok else "control_tower_insufficient_evidence",
        "reason_code": (
            "CONTROL_TOWER_PRIVACY_VIOLATION" if forbidden else (
                "CONTROL_TOWER_SNAPSHOT_READY" if ok else "CONTROL_TOWER_SNAPSHOT_INVALID")),
    }


def explain_snapshot(snapshot: object) -> str:
    if not isinstance(snapshot, dict):
        return "Posture snapshot: unknown."
    data = cast("dict[str, object]", snapshot)
    present = cast("list[object]", data.get("source_categories_present", []))
    missing = cast("list[object]", data.get("source_categories_missing", []))
    return (
        f"Posture snapshot [{data.get('snapshot_period_bucket', 'adhoc')}]: {len(present)} "
        f"source(s) present, {len(missing)} missing, overall risk "
        f"{data.get('overall_risk_bucket', 'unknown')}. "
        "Buckets, hashes, and reason codes only — no source, names, URLs, paths, or secrets."
    )
