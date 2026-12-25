"""Downstream feed adapters (Phase 13).

Projects canonical sensor traces into feed documents shaped for the existing Gateway, ADR, Trust,
and Red Team systems. Feeds reuse the downstream category vocabularies where possible and preserve
the privacy boundary — they carry only categories, buckets, hashes, and reason codes.
"""

from __future__ import annotations

from typing import cast

from codetrials.sensor.common import hash_obj
from codetrials.sensor.reasons import REPLAY_TARGETS, worst_risk_bucket
from codetrials.sensor.replay import ROUTING

_TARGET_STATE: dict[str, str] = {
    "gateway": "sensor_feed_ready",
    "adr": "sensor_feed_ready",
    "trust": "sensor_feed_ready",
    "redteam": "sensor_feed_ready",
}


def _relevant(events: list[dict[str, object]], target: str) -> list[dict[str, object]]:
    routes = ROUTING[target]
    selected: list[dict[str, object]] = []
    for event in events:
        category = str(event.get("event_category"))
        risk = str(event.get("risk_bucket"))
        if category in routes or (target == "redteam" and risk in ("high", "critical")):
            selected.append(event)
    return selected


def _feed_entry(event: dict[str, object]) -> dict[str, object]:
    return {
        "trace_hash": str(event.get("trace_id", "")),
        "source_system": str(event.get("source_system", "unknown")),
        "event_category": str(event.get("event_category", "unknown")),
        "tool_category": str(event.get("tool_category", "unknown")),
        "permission_category": str(event.get("permission_category", "unknown")),
        "decision_category": str(event.get("decision_category", "unknown")),
        "risk_bucket": str(event.get("risk_bucket", "unknown")),
        "artifact_hash": str(event.get("artifact_hash", "")),
    }


def build_feed(events: list[dict[str, object]], target: str) -> dict[str, object]:
    """Build a downstream feed document for a target (gateway/adr/trust/redteam)."""
    if target not in REPLAY_TARGETS:
        return {"target": target, "state": "sensor_replay_failed", "error": "unknown_target",
                "entries": [], "entry_count": 0}
    selected = _relevant(events, target)
    entries = [_feed_entry(event) for event in selected]
    risk = worst_risk_bucket(tuple(str(e["risk_bucket"]) for e in entries))
    disposition = (
        "critical" if risk == "critical" else
        "suspicious" if risk in ("high", "medium") else
        "clean" if entries else "unknown")
    return {
        "target": target,
        "state": _TARGET_STATE[target],
        "reason_code": "SENSOR_FEED_READY",
        "entry_count": len(entries),
        "worst_risk_bucket": risk,
        "disposition": disposition,
        "entries": entries,
        "feed_hash": hash_obj(entries),
    }


def feed_gateway(events: list[dict[str, object]]) -> dict[str, object]:
    return build_feed(events, "gateway")


def feed_adr(events: list[dict[str, object]]) -> dict[str, object]:
    return build_feed(events, "adr")


def feed_trust(events: list[dict[str, object]]) -> dict[str, object]:
    return build_feed(events, "trust")


def feed_redteam(events: list[dict[str, object]]) -> dict[str, object]:
    return build_feed(events, "redteam")


def explain(feed: object) -> str:
    if not isinstance(feed, dict):
        return "Feed: unknown."
    data = cast("dict[str, object]", feed)
    return (
        f"Sensor feed for {data.get('target', 'unknown')}: "
        f"{data.get('entry_count', 0)} entry(ies), "
        f"disposition {data.get('disposition', 'unknown')} "
        f"(worst risk {data.get('worst_risk_bucket', 'unknown')}). "
        "Categories, buckets, and hashes only; reuses the downstream feed schema."
    )
