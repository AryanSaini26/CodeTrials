"""Trust → Intelligence Network integration (Phase 26).

Contributes trust outcomes to the Intelligence Network as **aggregate-only buckets**. No raw
payloads, traces, prompts, diffs, logs, paths, repo names, names, emails, or secrets are ever
contributed.
"""

from __future__ import annotations

from typing import cast

from codetrials.trust.common import find_forbidden_keys, make_id

SCHEMA_VERSION = "1.0"

CONTRIBUTION_FIELDS: tuple[str, ...] = (
    "control_category_bucket",
    "framework_category_bucket",
    "evidence_freshness_bucket",
    "trust_score_bucket",
    "gap_category_bucket",
    "questionnaire_category_bucket",
    "inventory_coverage_bucket",
    "policy_coverage_bucket",
    "audit_integrity_bucket",
    "risk_bucket",
)


def trust_contribution_buckets(
    evaluation: dict[str, object] | None,
    score: dict[str, object] | None,
    gaps: dict[str, object] | None,
    framework_map: dict[str, object] | None = None,
) -> dict[str, object]:
    """Build the aggregate-only contribution the Trust Center sends to the Intelligence Network."""
    control_buckets: dict[str, int] = {}
    for raw in cast("list[object]", (evaluation or {}).get("results", []) or []):
        if isinstance(raw, dict):
            status = str(cast("dict[str, object]", raw).get("status"))
            control_buckets[status] = control_buckets.get(status, 0) + 1

    gap_buckets: dict[str, int] = {}
    for raw in cast("list[object]", (gaps or {}).get("gaps", []) or []):
        if isinstance(raw, dict):
            category = str(cast("dict[str, object]", raw).get("gap_category"))
            gap_buckets[category] = gap_buckets.get(category, 0) + 1

    contribution: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "trust_intelligence_contribution",
        "aggregate_only": True,
        "control_category_bucket": dict(sorted(control_buckets.items())),
        "gap_category_bucket": dict(sorted(gap_buckets.items())),
        "trust_score_bucket": (score or {}).get("overall_bucket", "unknown"),
        "framework_category_bucket": (framework_map or {}).get("framework_category", "unknown"),
        "risk_bucket": (score or {}).get("overall_bucket", "unknown"),
    }
    contribution["contribution_id"] = make_id(
        "cttrustintel", contribution["control_category_bucket"])
    return contribution


def contribution_is_aggregate_only(contribution: dict[str, object]) -> bool:
    if not contribution.get("aggregate_only"):
        return False
    return find_forbidden_keys(contribution) == []


def build_trust_advisories(contribution: dict[str, object]) -> list[dict[str, object]]:
    advisories: list[dict[str, object]] = []
    gaps = cast("dict[str, int]", contribution.get("gap_category_bucket", {}) or {})
    for category, count in sorted(gaps.items()):
        advisories.append({
            "advisory_category": category,
            "gap_count_bucket": "high" if count >= 3 else ("medium" if count > 1 else "low"),
            "recommended_action_category": "close_governance_gap",
        })
    return advisories


def trust_policy_pack(contribution: dict[str, object], label: str) -> dict[str, object]:
    advisories = build_trust_advisories(contribution)
    pack: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "trust_policy_pack",
        "label": label,
        "aggregate_only": True,
        "advisories": advisories,
        "advisory_count": len(advisories),
    }
    pack["pack_id"] = make_id("cttrustintelpack", {"label": label, "advisories": advisories})
    return pack
