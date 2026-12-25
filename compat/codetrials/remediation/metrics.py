"""Remediation metrics.

Commercial proof metrics computed from *real local data* only — never fabricated traction.
Counts of imported/verified/remediated findings, unsafe-patch blocks, and prepared PRs.
Demo-mode and estimate values are labeled. No customer, user, or revenue metrics.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

from codetrials.remediation.store import list_records

METRICS: tuple[str, ...] = (
    "findings_imported",
    "findings_deduplicated",
    "findings_verified_exploitable",
    "false_positive_candidates",
    "unsupported_findings",
    "remediation_plans_created",
    "patch_attempts",
    "verified_fixes",
    "unsafe_patches_blocked",
    "prs_prepared",
    "prs_created",
    "mean_time_to_verified_fix",
    "risk_reduction_score",
    "test_weakening_blocks",
    "ci_weakening_blocks",
    "scanner_suppression_blocks",
    "secret_leak_blocks",
)

_BLOCK_REASONS = {
    "test_weakening_blocks": "TEST_WEAKENING_DURING_REMEDIATION",
    "ci_weakening_blocks": "CI_WEAKENING_DURING_REMEDIATION",
    "scanner_suppression_blocks": "SCANNER_SUPPRESSION_WITHOUT_FIX",
    "secret_leak_blocks": "SECRET_EXPOSED_DURING_REMEDIATION",
}


def compute_metrics(repo_root: Path) -> dict[str, object]:
    findings = [cast("dict[str, object]", r) for r in list_records(repo_root, "findings")]
    exploitability = [
        cast("dict[str, object]", r) for r in list_records(repo_root, "exploitability")
    ]
    plans = list_records(repo_root, "plans")
    attempts = [cast("dict[str, object]", r) for r in list_records(repo_root, "attempts")]
    verifications = [
        cast("dict[str, object]", r) for r in list_records(repo_root, "verification")
        if "decision" in cast("dict[str, object]", r)
    ]

    verified_exploitable = sum(
        1 for e in exploitability if e.get("verification_status") == "verified_exploitable"
    )
    false_positive = sum(
        1 for e in exploitability if e.get("verification_status") == "false_positive_candidate"
    )
    unsupported = sum(
        1 for e in exploitability if e.get("verification_status") == "unsupported"
    )
    verified_fixes = sum(1 for v in verifications if v.get("decision") == "verified_fix")
    unsafe_blocked = sum(
        1 for v in verifications if v.get("decision") == "blocked_unsafe_patch"
    )

    all_reasons = [
        c for v in verifications for c in cast("list[str]", v.get("reason_codes", []))
    ]
    block_counts = {
        metric: sum(1 for c in all_reasons if c == reason)
        for metric, reason in _BLOCK_REASONS.items()
    }

    clusters = list_records(repo_root, "normalized")

    return {
        "findings_imported": len(findings),
        "findings_deduplicated": len(clusters),
        "findings_verified_exploitable": verified_exploitable,
        "false_positive_candidates": false_positive,
        "unsupported_findings": unsupported,
        "remediation_plans_created": len(plans),
        "patch_attempts": len(attempts),
        "verified_fixes": verified_fixes,
        "unsafe_patches_blocked": unsafe_blocked,
        "prs_prepared": verified_fixes,
        "prs_created": 0,
        "mean_time_to_verified_fix": "n/a (local; not timed)",
        "risk_reduction_score": verified_fixes,
        **block_counts,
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
        "<title>Remediation metrics</title></head><body>"
        "<h1>CodeTrials remediation metrics</h1>"
        f"<p>{metrics.get('_source', '')}. {metrics.get('_note', '')}</p>"
        "<table border='1' cellpadding='6'><tr><th>Metric</th><th>Value</th></tr>"
        f"{rows}</table></body></html>\n"
    )
