"""Source-free Control Tower feed adapters for existing CodeTrials systems (Phase 17).

Projects the continuous-monitoring posture into compact, source-free feeds that existing systems
(Trust Center, Agentic Exposure, ADR, Live GitHub/CI, Launch Kit) can consume as additional
evidence. These are read-only projections — they never open tickets, send events, remediate, or
rebuild the target systems. Hashes, buckets, categories, and reason codes only.
"""

from __future__ import annotations

from typing import cast

from codetrials.control_tower.common import find_forbidden_keys, hash_obj
from codetrials.control_tower.reasons import FEED_TARGETS

SCHEMA_VERSION = "1.0"

FEED_FILENAMES: dict[str, str] = {
    "trust": "trust-control-tower-feed.json",
    "exposure": "exposure-control-tower-feed.json",
    "adr": "adr-control-tower-feed.json",
    "live": "live-control-tower-feed.json",
    "launch": "launch-control-tower-feed.json",
}


def _get(artifact: object, key: str, default: str = "unknown") -> str:
    if isinstance(artifact, dict):
        value = cast("dict[str, object]", artifact).get(key)
        if value is not None:
            return str(value)
    return default


def _count_bucket(value: str) -> str:
    try:
        count = int(value)
    except (TypeError, ValueError):
        return "unknown"
    if count == 0:
        return "none"
    if count <= 2:
        return "few"
    if count <= 5:
        return "several"
    return "many"


def _first_mobilization(mobilization: object) -> str:
    if isinstance(mobilization, dict):
        actions = cast("dict[str, object]", mobilization).get("actions")
        if isinstance(actions, list) and actions and isinstance(actions[0], dict):
            return str(cast("dict[str, object]", actions[0]).get("mobilization_category", "none"))
    return "none"


def build_feed(
    target: str,
    *,
    snapshot: dict[str, object] | None = None,
    drift: dict[str, object] | None = None,
    controls: dict[str, object] | None = None,
    slo: dict[str, object] | None = None,
    triage: dict[str, object] | None = None,
    mobilization: dict[str, object] | None = None,
    proof: dict[str, object] | None = None,
    label: str = "local_demo",
) -> dict[str, object]:
    """Build a source-free Control Tower feed projection for a target system."""
    target = target if target in FEED_TARGETS else "trust"
    missing = [
        name for name, value in (("snapshot", snapshot), ("drift", drift))
        if not isinstance(value, dict)]

    feed: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "feed_target": target,
        "label": label,
        "snapshot_hash": _get(snapshot, "snapshot_hash"),
        "drift_severity_bucket": _get(drift, "worst_drift_severity_bucket", "none"),
        "control_failure_bucket": _count_bucket(_get(controls, "failing_count", "0")),
        "slo_breach_bucket": _count_bucket(_get(slo, "breached_count", "0")),
        "triage_priority_bucket": _get(triage, "top_priority_bucket", "low"),
        "mobilization_category": _first_mobilization(mobilization),
        "proof_status_bucket": _get(proof, "proof_status", "control_tower_proof_invalid"),
        "evidence_freshness_bucket": "missing" if missing else _get(
            snapshot, "evidence_freshness_bucket", "fresh"),
        "artifact_hashes": {
            "snapshot": _get(snapshot, "artifact_hash"),
            "control_tower_proof": _get(proof, "artifact_hash"),
        },
        "limitations": [
            "control_tower_feed_is_source_free_evidence_only",
            "control_tower_feed_does_not_export_open_tickets_or_remediate",
        ],
        "reason_codes": (
            ["CONTROL_TOWER_FEED_READY"] if not missing
            else ["CONTROL_TOWER_FEED_READY", "CONTROL_TOWER_SNAPSHOT_INVALID"]),
        "reason_code": "CONTROL_TOWER_FEED_READY",
    }
    feed["artifact_hash"] = hash_obj(feed)
    if find_forbidden_keys(feed):
        feed["reason_code"] = "CONTROL_TOWER_PRIVACY_VIOLATION"
    return feed


def feed_filename(target: str) -> str:
    return FEED_FILENAMES.get(target, "trust-control-tower-feed.json")


def validate_feed(feed: object) -> dict[str, object]:
    if not isinstance(feed, dict):
        return {"valid": False, "forbidden": [], "reason_code": "CONTROL_TOWER_FEED_READY"}
    data = cast("dict[str, object]", feed)
    forbidden = find_forbidden_keys(data)
    structural = str(data.get("feed_target", "")) in FEED_TARGETS
    ok = structural and not forbidden
    return {
        "valid": ok,
        "forbidden": forbidden,
        "reason_code": (
            "CONTROL_TOWER_PRIVACY_VIOLATION" if forbidden else "CONTROL_TOWER_FEED_READY"),
    }


def explain_feed(feed: object) -> str:
    if not isinstance(feed, dict):
        return "Control Tower feed: unknown."
    data = cast("dict[str, object]", feed)
    return (
        f"Control Tower feed -> {data.get('feed_target', 'unknown')}: drift "
        f"{data.get('drift_severity_bucket', 'none')}, SLO breach "
        f"{data.get('slo_breach_bucket', 'none')}. "
        "Source-free evidence only — never exports, opens tickets, or remediates."
    )
