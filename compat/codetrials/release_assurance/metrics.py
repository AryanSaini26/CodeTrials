"""Release-assurance metrics.

Commercial and technical proof metrics computed from *real local data* only — never fabricated
production, customer, or revenue figures. Counts of evaluated releases, gate decisions, monitor
packs, rollback plans, and post-release outcomes. Demo and estimate values are labelled.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

METRICS: tuple[str, ...] = (
    "release_candidates_evaluated",
    "ai_generated_releases",
    "release_allowed",
    "release_allowed_with_monitoring",
    "release_blocked",
    "release_requires_approval",
    "release_hold",
    "monitor_packs_generated",
    "rollback_plans_generated",
    "post_release_outcomes_healthy",
    "post_release_outcomes_degraded",
    "post_release_outcomes_unsafe",
    "rollback_recommended",
    "rollback_required",
    "missing_evidence_blocks",
    "security_regression_blocks",
    "mean_time_to_detection_bucket",
    "mean_time_to_rollback_bucket",
)


def compute_metrics(repo_root: Path) -> dict[str, object]:
    from codetrials.release_assurance.store import latest_dir, list_records

    releases = [cast("dict[str, object]", r) for r in list_records(repo_root, "releases")]
    outcomes = [cast("dict[str, object]", r) for r in list_records(repo_root, "outcomes")]
    attestations = list_records(repo_root, "attestations")

    candidates = [r for r in releases if str(r.get("release_candidate_id", "")).startswith(
        "ctrel_") and "change_type" in r]
    gate_results = [r for r in releases if "decision" in r and str(
        r.get("decision", "")).startswith("release_")]
    rollback_plans = [r for r in releases if str(
        r.get("rollback_plan_id", "")).startswith("ctrollback_")]

    def _count_decision(value: str) -> int:
        return sum(1 for r in gate_results if r.get("decision") == value)

    def _count_outcome(value: str) -> int:
        return sum(1 for r in outcomes if r.get("decision") == value)

    monitor_pack_present = (latest_dir(repo_root) / "monitor-pack" / "manifest.json").is_file()

    return {
        "release_candidates_evaluated": len(candidates),
        "ai_generated_releases": sum(
            1 for r in candidates if r.get("change_type") == "ai_generated"),
        "release_allowed": _count_decision("release_allowed"),
        "release_allowed_with_monitoring": _count_decision("release_allowed_with_monitoring"),
        "release_blocked": _count_decision("release_blocked"),
        "release_requires_approval": _count_decision("release_requires_approval"),
        "release_hold": _count_decision("release_hold"),
        "monitor_packs_generated": 1 if monitor_pack_present else 0,
        "rollback_plans_generated": len(rollback_plans),
        "post_release_outcomes_healthy": _count_outcome("release_outcome_healthy"),
        "post_release_outcomes_degraded": _count_outcome("release_outcome_degraded"),
        "post_release_outcomes_unsafe": _count_outcome("release_outcome_unsafe"),
        "rollback_recommended": sum(1 for r in outcomes if r.get("rollback_recommended")),
        "rollback_required": sum(1 for r in outcomes if r.get("rollback_required")),
        "missing_evidence_blocks": sum(
            1 for r in gate_results
            if "MISSING_ACV_EVIDENCE" in cast("list[object]", r.get("reason_codes", []))),
        "security_regression_blocks": sum(
            1 for r in outcomes
            if "POST_RELEASE_SECURITY_REGRESSION" in cast(
                "list[object]", r.get("reason_codes", []))),
        "attestations_generated": len(attestations),
        "mean_time_to_detection_bucket": "n/a (local; not timed)",
        "mean_time_to_rollback_bucket": "n/a (local; not timed)",
        "_source": "real local data",
        "_note": "No production, customer, or revenue metrics are computed. Demo/estimate "
                 "values are labelled.",
    }


def metrics_report_html(metrics: dict[str, object]) -> str:
    rows = "".join(
        f"<tr><td>{k}</td><td>{v}</td></tr>"
        for k, v in metrics.items() if not k.startswith("_")
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Release-assurance metrics</title></head><body>"
        "<h1>CodeTrials release-assurance metrics</h1>"
        f"<p>{metrics.get('_source', '')}. {metrics.get('_note', '')}</p>"
        "<table border='1' cellpadding='6'><tr><th>Metric</th><th>Value</th></tr>"
        f"{rows}</table></body></html>\n"
    )
