"""Sensor runtime metrics (Phase 14).

Aggregates local runtime counters from stored sensor artifacts. All metrics are clearly labeled
``local_demo`` — there are no production, customer, or revenue metrics. Public-safe: counts and
buckets only.
"""

from __future__ import annotations

from typing import cast

METRIC_FIELDS: tuple[str, ...] = (
    "events_ingested",
    "events_normalized",
    "events_rejected_privacy",
    "events_exported",
    "event_store_entries",
    "replay_events",
    "replay_skipped_events",
    "gateway_feed_events",
    "adr_feed_events",
    "trust_feed_events",
    "proofs_generated",
)


def _count_events(payload: object) -> int:
    if isinstance(payload, dict):
        value = cast("dict[str, object]", payload).get("event_count")
        if isinstance(value, int):
            return value
        events = cast("dict[str, object]", payload).get("events")
        if isinstance(events, list):
            return len(cast("list[object]", events))
    return 0


def build_metrics(artifacts: dict[str, object]) -> dict[str, object]:
    """Build sensor metrics from a mapping of artifact-name -> loaded content."""
    ingested = sum(_count_events(artifacts.get(name)) for name in (
        "github-events.json", "mcp-events.json", "ci-events.json", "local-agent-events.json"))
    normalized = _count_events(artifacts.get("agent-traces"))
    privacy = artifacts.get("privacy-check.json")
    rejected = 0
    if isinstance(privacy, dict):
        value = cast("dict[str, object]", privacy).get("rejected_count")
        rejected = value if isinstance(value, int) else 0
    store_entries = _store_entries(artifacts.get("sensor-event-store"))
    replay = artifacts.get("replay-result.json")
    replay_events = _count_events(replay)
    replay_skipped = 0
    if isinstance(replay, dict):
        value = cast("dict[str, object]", replay).get("skipped")
        replay_skipped = value if isinstance(value, int) else 0
    metrics: dict[str, object] = {
        "mode": "local_demo",
        "events_ingested": ingested,
        "events_normalized": normalized,
        "events_rejected_privacy": rejected,
        "events_exported": _count_events(artifacts.get("export-metadata")),
        "event_store_entries": store_entries,
        "replay_events": replay_events,
        "replay_skipped_events": replay_skipped,
        "gateway_feed_events": _feed_count(artifacts.get("gateway-sensor-feed.json")),
        "adr_feed_events": _feed_count(artifacts.get("adr-sensor-feed.json")),
        "trust_feed_events": _feed_count(artifacts.get("trust-sensor-feed.json")),
        "proofs_generated": 1 if artifacts.get("sensor-proof.json") else 0,
    }
    return metrics


def _store_entries(payload: object) -> int:
    if isinstance(payload, str):
        return len([line for line in payload.splitlines() if line.strip()])
    return 0


def _feed_count(payload: object) -> int:
    if isinstance(payload, dict):
        value = cast("dict[str, object]", payload).get("entry_count")
        if isinstance(value, int):
            return value
    return 0


def render_html(metrics: dict[str, object]) -> str:
    rows = "".join(
        f"<tr><td>{field}</td><td>{metrics.get(field, 0)}</td></tr>" for field in METRIC_FIELDS)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Sensor metrics</title></head><body>"
        "<h1>CodeTrials sensor metrics</h1>"
        "<p><strong>Local demo metrics.</strong> Fixture data only; not production or customer "
        "metrics.</p>"
        "<table border='1' cellpadding='6'><tr><th>Metric</th><th>Count</th></tr>"
        f"{rows}</table></body></html>\n"
    )
