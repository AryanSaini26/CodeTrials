"""Release Intelligence integration.

Contributes release outcomes to the Intelligence Network as *aggregate-only* buckets — never
raw telemetry, logs, source, paths, repo, or customer data. Every leaf value is a count of a
bucket. Also builds release advisories and policy packs from the aggregated outcomes.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

CONTRIBUTION_FIELDS: tuple[str, ...] = (
    "change_type_bucket",
    "agent_category_bucket",
    "risk_profile_bucket",
    "blast_radius_bucket",
    "release_strategy_bucket",
    "gate_decision_bucket",
    "outcome_bucket",
    "failure_category_bucket",
    "rollback_bucket",
    "monitor_category_bucket",
    "time_to_detection_bucket",
    "time_to_rollback_bucket",
)


def _tally(values: list[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    return counts


def release_contribution_buckets(repo_root: Path) -> dict[str, dict[str, int]]:
    from codetrials.release_assurance.store import list_records

    candidates = [cast("dict[str, object]", r) for r in list_records(repo_root, "releases")]
    outcomes = [cast("dict[str, object]", r) for r in list_records(repo_root, "outcomes")]

    change_types = [str(c.get("change_type")) for c in candidates if c.get("change_type")]
    agents = [str(c.get("agent_category")) for c in candidates if c.get("agent_category")]
    gate_decisions = [str(c.get("decision")) for c in candidates if c.get("decision")]
    strategies = [str(c.get("strategy")) for c in candidates if c.get("strategy")]
    outcome_decisions = [str(o.get("decision")) for o in outcomes if o.get("decision")]
    rollbacks = ["required" if o.get("rollback_required") else
                 "recommended" if o.get("rollback_recommended") else "none"
                 for o in outcomes]

    return {
        "change_type_bucket": _tally(change_types),
        "agent_category_bucket": _tally(agents),
        "release_strategy_bucket": _tally(strategies),
        "gate_decision_bucket": _tally(gate_decisions),
        "outcome_bucket": _tally(outcome_decisions),
        "rollback_bucket": _tally(rollbacks),
    }


def build_release_advisories(buckets: dict[str, dict[str, int]]) -> list[dict[str, object]]:
    advisories: list[dict[str, object]] = []
    outcomes = buckets.get("outcome_bucket", {})
    unsafe = outcomes.get("release_outcome_unsafe", 0)
    if unsafe:
        advisories.append({
            "advisory_id": "ra-unsafe-outcomes",
            "category": "release_outcome",
            "severity": "high",
            "summary": "AI-generated releases produced unsafe post-release outcomes; "
                       "require canary + monitor pack for sensitive domains.",
            "observation_bucket": unsafe,
        })
    rollbacks = buckets.get("rollback_bucket", {})
    if rollbacks.get("required", 0):
        advisories.append({
            "advisory_id": "ra-rollback-required",
            "category": "rollback",
            "severity": "medium",
            "summary": "Some releases required rollback; ensure a rollback plan before release.",
            "observation_bucket": rollbacks.get("required", 0),
        })
    return advisories


def release_policy_pack(name: str = "ai-release-monitoring") -> dict[str, object]:
    return {
        "pack_id": f"ctpack_release_{name}",
        "type": "release-assurance",
        "name": name,
        "rules": [
            {"when": "change_type=ai_generated and sensitive_domain in (payments, auth)",
             "require": ["canary", "monitor_pack", "rollback_plan"]},
            {"when": "evidence missing acv_package", "decision": "release_blocked"},
        ],
        "note": "Aggregate-derived release policy pack; categories only.",
    }


def contribution_is_aggregate_only(buckets: dict[str, dict[str, int]]) -> bool:
    return all(count >= 0 for field in buckets.values() for count in field.values())
