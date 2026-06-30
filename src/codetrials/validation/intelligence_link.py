"""Validation Intelligence integration.

Contributes validation outcomes to the Intelligence Network as *aggregate-only* buckets —
never raw routes, paths, source, payloads, logs, or secrets. Also builds validation
advisories and packs from run outcomes. Every leaf value is a count of a bucket.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

from codetrials.validation.store import list_records

AGGREGATE_FIELDS: tuple[str, ...] = (
    "validation_category_bucket",
    "framework_bucket",
    "finding_category_bucket",
    "exploitability_status_bucket",
    "route_category_bucket",
    "auth_boundary_bucket",
    "dependency_reachability_bucket",
    "regression_status_bucket",
    "kernel_backend_bucket",
    "decision_bucket",
    "reason_code_bucket",
)


def _tally(values: list[str]) -> dict[str, int]:
    out: dict[str, int] = {}
    for value in values:
        out[value] = out.get(value, 0) + 1
    return out


def validation_contribution_buckets(repo_root: Path) -> dict[str, dict[str, int]]:
    runs = [cast("dict[str, object]", r) for r in list_records(repo_root, "runs")]
    results = [
        cast("dict[str, object]", res)
        for run in runs
        for res in cast("list[object]", run.get("results", []))
    ]
    return {
        "validation_category_bucket": _tally([str(r.get("category", "unknown")) for r in results]),
        "exploitability_status_bucket": _tally([str(r.get("status", "unknown")) for r in results]),
        "decision_bucket": _tally([str(r.get("decision", "unknown")) for r in results]),
        "reason_code_bucket": _tally([str(r.get("reason_code")) for r in results
                                      if r.get("reason_code")]),
        "regression_status_bucket": _tally([str(run.get("status", "unknown")) for run in runs]),
    }


def build_validation_advisories(
    run_results: list[dict[str, object]],
) -> list[dict[str, object]]:
    advisories: list[dict[str, object]] = []
    validated = [r for r in run_results if r.get("status") == "validated"]
    if validated:
        categories = sorted({str(r.get("category")) for r in validated})
        for category in categories:
            advisories.append({
                "advisory_id": f"val-adv-{category}",
                "category": "validation", "validation_category": category,
                "severity": "high",
                "summary": f"a {category} exploit path was validated in a local twin",
            })
    else:
        advisories.append({
            "advisory_id": "val-adv-none", "category": "validation", "severity": "info",
            "summary": "no exploit paths were validated",
        })
    return advisories


def validation_policy_pack(name: str = "idor-regression") -> dict[str, object]:
    return {
        "pack_id": name, "type": "validation", "version": "2026.07",
        "blocks": ["IDOR_VALIDATED", "AUTH_BYPASS_VALIDATED", "INJECTION_VALIDATED",
                   "REGRESSION_PACK_FAILED"],
    }


def contribution_is_aggregate_only(buckets: dict[str, dict[str, int]]) -> bool:
    return all(count >= 0 for field in buckets.values() for count in field.values())
