"""Feeds into existing systems (Phase 19).

Feed routing outcomes back into CodeTrials (Trust, Control Tower, Launch, ADR) as aggregate,
source-free summaries. Feeds carry finding hash, destination category, route/export/privacy status
buckets, evidence freshness bucket, and reason codes only.
"""

from __future__ import annotations

from typing import cast

from codetrials.evidence_router.common import find_forbidden_keys, hash_obj
from codetrials.evidence_router.reasons import FEED_TARGETS

SCHEMA_VERSION = "1.0"


def _get(payload: object, key: str, default: str = "unknown") -> str:
    if isinstance(payload, dict):
        value = cast("dict[str, object]", payload).get(key)
        if value is not None and not isinstance(value, (dict, list)):
            return str(value)
    return default


def build_feed(
    target: str,
    *,
    finding: object = None,
    decision: object = None,
    evidence: object = None,
    export_proof: object = None,
    label: str = "local_demo",
) -> dict[str, object]:
    """Build a source-free feed for a downstream target."""
    target = target if target in FEED_TARGETS else "trust"
    feed: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "feed_target": target,
        "finding_hash": _get(finding, "finding_hash"),
        "destination_category": _get(decision, "destination_category"),
        "route_status_bucket": _get(decision, "route_state"),
        "export_proof_status_bucket": _get(export_proof, "proof_status"),
        "privacy_status_bucket": _get(export_proof, "privacy_status_bucket", "passed"),
        "evidence_freshness_bucket": _get(evidence, "coverage_bucket", "none"),
        "reason_codes": ["ROUTER_REPORT_READY"],
        "limitations": [
            "feed_is_aggregate_and_source_free_buckets_and_hashes_only",
        ],
    }
    feed["artifact_hash"] = hash_obj({k: v for k, v in feed.items() if k != "artifact_hash"})
    if find_forbidden_keys(feed):
        feed["reason_codes"] = ["ROUTER_PRIVACY_VIOLATION"]
    return feed


def feed_filename(target: str) -> str:
    target = target if target in FEED_TARGETS else "trust"
    return f"{target}-router-feed.json"


def validate_feed(feed: object) -> dict[str, object]:
    errors: list[str] = []
    if not isinstance(feed, dict):
        return {"valid": False, "errors": ["feed is not a mapping"],
                "reason_code": "ROUTER_REPORT_READY"}
    data = cast("dict[str, object]", feed)
    if data.get("feed_target") not in FEED_TARGETS:
        errors.append("unknown feed_target")
    if not data.get("artifact_hash"):
        errors.append("missing artifact_hash")
    forbidden = find_forbidden_keys(data)
    if forbidden:
        errors.append(f"forbidden keys: {', '.join(sorted(set(forbidden)))}")
    ok = not errors
    return {
        "valid": ok,
        "errors": errors,
        "reason_code": "ROUTER_PRIVACY_VIOLATION" if forbidden else "ROUTER_REPORT_READY",
    }


def explain_feed(feed: object) -> str:
    if not isinstance(feed, dict):
        return "Feed: unknown."
    data = cast("dict[str, object]", feed)
    return (
        f"Feed [{data.get('feed_target', 'unknown')}]: route "
        f"{data.get('route_status_bucket', 'unknown')}, export proof "
        f"{data.get('export_proof_status_bucket', 'unknown')}. Aggregate, source-free."
    )
