"""ADR → Intelligence Network integration (Phase 32).

Contributes ADR outcomes to the Intelligence Network as **aggregate-only buckets**. No raw payloads,
traces, prompts, diffs, logs, paths, repo names, names, emails, or secrets are ever contributed.
"""

from __future__ import annotations

from typing import cast

from codetrials.adr.common import find_forbidden_keys, make_id

SCHEMA_VERSION = "1.0"

CONTRIBUTION_FIELDS: tuple[str, ...] = (
    "detection_category_bucket",
    "session_risk_bucket",
    "incident_category_bucket",
    "response_category_bucket",
    "control_category_bucket",
    "policy_decision_bucket",
    "gateway_decision_bucket",
    "data_label_bucket",
    "credential_scope_bucket",
    "tool_category_bucket",
    "agent_category_bucket",
    "risk_bucket",
)


def adr_contribution_buckets(
    detection_results: dict[str, object] | None,
    incidents: dict[str, object] | None,
    score: dict[str, object] | None,
) -> dict[str, object]:
    """Build the aggregate-only contribution ADR sends to the Intelligence Network."""
    detection_categories: dict[str, int] = {}
    for result in cast(
        "list[dict[str, object]]", (detection_results or {}).get("results", []) or []
    ):
        for detection in cast("list[dict[str, object]]", result.get("detections", []) or []):
            category = str(detection.get("detection_category"))
            detection_categories[category] = detection_categories.get(category, 0) + 1

    incident_categories: dict[str, int] = {}
    for inc in cast("list[dict[str, object]]", (incidents or {}).get("incidents", []) or []):
        category = str(inc.get("incident_category"))
        incident_categories[category] = incident_categories.get(category, 0) + 1

    contribution: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "adr_intelligence_contribution",
        "aggregate_only": True,
        "detection_category_bucket": dict(sorted(detection_categories.items())),
        "incident_category_bucket": dict(sorted(incident_categories.items())),
        "session_risk_bucket": (detection_results or {}).get(
            "overall_session_state", "session_clean"),
        "risk_bucket": (score or {}).get("overall_risk_bucket", "unknown"),
    }
    contribution["contribution_id"] = make_id(
        "ctadrintel", contribution["detection_category_bucket"])
    return contribution


def contribution_is_aggregate_only(contribution: dict[str, object]) -> bool:
    if not contribution.get("aggregate_only"):
        return False
    return find_forbidden_keys(contribution) == []


def build_adr_advisories(contribution: dict[str, object]) -> list[dict[str, object]]:
    """Build public-safe advisories from aggregate ADR contribution buckets."""
    advisories: list[dict[str, object]] = []
    categories = cast(
        "dict[str, int]", contribution.get("incident_category_bucket", {}) or {})
    for category, count in sorted(categories.items()):
        advisories.append({
            "advisory_category": category,
            "incident_count_bucket": "high" if count >= 3 else ("medium" if count > 1 else "low"),
            "recommended_action_category": "review_and_tune_detections",
        })
    return advisories


def adr_policy_pack(contribution: dict[str, object], label: str) -> dict[str, object]:
    """Build an aggregate ADR policy pack for the Intelligence Network."""
    advisories = build_adr_advisories(contribution)
    pack: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "adr_policy_pack",
        "label": label,
        "aggregate_only": True,
        "advisories": advisories,
        "advisory_count": len(advisories),
    }
    pack["pack_id"] = make_id("ctadrintelpack", {"label": label, "advisories": advisories})
    return pack
