"""Sensor → Intelligence Network integration (Phase 21).

Contributes sensor outcomes to the Intelligence Network as **aggregate-only buckets**. No raw
payloads, traces, prompts, diffs, logs, paths, repo names, names, emails, URLs, or secrets are ever
contributed — only category and risk distributions.
"""

from __future__ import annotations

from typing import cast

from codetrials.sensor.common import find_forbidden_keys, make_id

SCHEMA_VERSION = "1.0"

CONTRIBUTION_FIELDS: tuple[str, ...] = (
    "event_category_bucket",
    "source_system_bucket",
    "agent_category_bucket",
    "tool_category_bucket",
    "permission_category_bucket",
    "data_label_bucket",
    "privacy_rejection_bucket",
    "export_format_bucket",
    "replay_status_bucket",
    "risk_bucket",
)


def _distribution(events: list[dict[str, object]], field: str) -> dict[str, int]:
    buckets: dict[str, int] = {}
    for event in events:
        value = str(event.get(field, "unknown"))
        buckets[value] = buckets.get(value, 0) + 1
    return dict(sorted(buckets.items()))


def sensor_contribution_buckets(
    events: list[dict[str, object]],
    *,
    privacy_rejected: int = 0,
    export_formats: list[str] | None = None,
    replay_status: str = "unknown",
) -> dict[str, object]:
    """Build the aggregate-only contribution the sensor sends to the Intelligence Network."""
    label_buckets: dict[str, int] = {}
    for event in events:
        labels = event.get("data_labels")
        if isinstance(labels, list):
            for label in cast("list[object]", labels):
                key = str(label)
                label_buckets[key] = label_buckets.get(key, 0) + 1
    contribution: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "sensor_intelligence_contribution",
        "aggregate_only": True,
        "event_category_bucket": _distribution(events, "event_category"),
        "source_system_bucket": _distribution(events, "source_system"),
        "agent_category_bucket": _distribution(events, "agent_category"),
        "tool_category_bucket": _distribution(events, "tool_category"),
        "permission_category_bucket": _distribution(events, "permission_category"),
        "data_label_bucket": dict(sorted(label_buckets.items())),
        "privacy_rejection_bucket": "high" if privacy_rejected >= 3 else (
            "medium" if privacy_rejected > 0 else "none"),
        "export_format_bucket": sorted(export_formats or []),
        "replay_status_bucket": replay_status,
        "risk_bucket": _distribution(events, "risk_bucket"),
    }
    contribution["contribution_id"] = make_id(
        "ctsensorintel", contribution["event_category_bucket"])
    return contribution


def contribution_is_aggregate_only(contribution: dict[str, object]) -> bool:
    if not contribution.get("aggregate_only"):
        return False
    return find_forbidden_keys(contribution) == []


def build_sensor_advisories(contribution: dict[str, object]) -> list[dict[str, object]]:
    advisories: list[dict[str, object]] = []
    risks = cast("dict[str, int]", contribution.get("risk_bucket", {}) or {})
    for bucket in ("high", "critical"):
        count = risks.get(bucket, 0)
        if count:
            advisories.append({
                "advisory_category": f"{bucket}_risk_telemetry",
                "count_bucket": "high" if count >= 3 else ("medium" if count > 1 else "low"),
                "recommended_action_category": "review_agent_telemetry",
            })
    if str(contribution.get("privacy_rejection_bucket")) in ("medium", "high"):
        advisories.append({
            "advisory_category": "privacy_rejections_observed",
            "count_bucket": str(contribution.get("privacy_rejection_bucket")),
            "recommended_action_category": "tighten_source_free_capture",
        })
    return advisories


def sensor_policy_pack(contribution: dict[str, object], label: str) -> dict[str, object]:
    advisories = build_sensor_advisories(contribution)
    pack: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "sensor_policy_pack",
        "label": label,
        "aggregate_only": True,
        "advisories": advisories,
        "advisory_count": len(advisories),
    }
    pack["pack_id"] = make_id("ctsensorintelpack", {"label": label, "advisories": advisories})
    return pack
