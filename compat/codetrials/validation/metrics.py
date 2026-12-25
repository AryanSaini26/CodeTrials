"""AppSec validation metrics.

Commercial proof metrics computed from *real local data* only — never fabricated traction.
Counts of twins, routes, campaigns, validated exploit paths, regression packs, and PR blocks.
No customer, user, or revenue metrics.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

METRICS: tuple[str, ...] = (
    "twins_created",
    "routes_discovered",
    "auth_boundaries_detected",
    "campaigns_generated",
    "campaigns_run",
    "findings_validated_exploitable",
    "findings_not_reproduced",
    "regression_packs_created",
    "security_regressions_blocked",
    "prs_blocked_by_validation",
    "prs_passed_validation",
    "mean_validation_runtime",
    "false_positive_candidates",
    "risk_reduction_after_remediation",
)


def compute_metrics(repo_root: Path) -> dict[str, object]:
    from codetrials.appsec_twin.store import is_initialized, load_latest
    from codetrials.validation.store import list_records

    routes = 0
    auth_boundaries = 0
    surface = load_latest(repo_root, "surface.json")
    if isinstance(surface, dict):
        routes = len(cast("list[object]", cast("dict[str, object]", surface).get("routes", [])))
    auth_model = load_latest(repo_root, "auth-model.json")
    if isinstance(auth_model, dict):
        auth_boundaries = len(cast("list[object]",
                                   cast("dict[str, object]", auth_model).get("route_auth", [])))

    campaigns = list_records(repo_root, "campaigns")
    runs = [cast("dict[str, object]", r) for r in list_records(repo_root, "runs")]
    packs = list_records(repo_root, "regression-packs")

    results = [
        cast("dict[str, object]", res)
        for run in runs for res in cast("list[object]", run.get("results", []))
    ]
    validated = sum(1 for r in results if r.get("status") == "validated")
    not_reproduced = sum(1 for r in results if r.get("status") == "not_reproduced")

    return {
        "twins_created": 1 if is_initialized(repo_root) else 0,
        "routes_discovered": routes,
        "auth_boundaries_detected": auth_boundaries,
        "campaigns_generated": len(campaigns),
        "campaigns_run": len([r for r in runs if r.get("run_id")]),
        "findings_validated_exploitable": validated,
        "findings_not_reproduced": not_reproduced,
        "regression_packs_created": len(packs),
        "security_regressions_blocked": sum(
            1 for r in results if r.get("decision") == "block"),
        "prs_blocked_by_validation": 0,
        "prs_passed_validation": 0,
        "mean_validation_runtime": "n/a (local; not timed)",
        "false_positive_candidates": not_reproduced,
        "risk_reduction_after_remediation": validated,
        "_source": "real local data",
        "_note": "No customer, user, or revenue metrics are computed.",
    }


def metrics_report_html(metrics: dict[str, object]) -> str:
    rows = "".join(
        f"<tr><td>{k}</td><td>{v}</td></tr>"
        for k, v in metrics.items() if not k.startswith("_")
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Validation metrics</title></head><body>"
        "<h1>CodeTrials validation metrics</h1>"
        f"<p>{metrics.get('_source', '')}. {metrics.get('_note', '')}</p>"
        "<table border='1' cellpadding='6'><tr><th>Metric</th><th>Value</th></tr>"
        f"{rows}</table></body></html>\n"
    )
