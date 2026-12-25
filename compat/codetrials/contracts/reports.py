"""Weekly, executive, and quarterly assurance reports (Trials 041-043).

Source-free reports that support recurring enterprise sales: a weekly assurance report, an executive
report, and a quarterly business review. They carry categories, buckets, counts, hashes, and
signatures only, and make no fabricated savings, ROI, or incident-prevention claims.
"""

from __future__ import annotations

import html
from typing import cast

from codetrials.contracts.common import find_forbidden_keys, hash_obj

SCHEMA_VERSION = "1.0"


def _get(payload: object, key: str, default: str = "unknown") -> str:
    if isinstance(payload, dict):
        value = cast("dict[str, object]", payload).get(key)
        if value is not None and not isinstance(value, (dict, list)):
            return str(value)
    return default


def build_weekly(
    *, run: object, trend: object = None, exceptions: object = None,
    remediation: object = None, proof: object = None, label: str = "local_demo",
) -> dict[str, object]:
    """Build a source-free weekly assurance report."""
    report: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "period_bucket": "weekly",
        "contract_status": _get(run, "contract_status"),
        "objective_summary": {
            "met_count": _get(run, "met_count", "0"),
            "at_risk_count": _get(run, "at_risk_count", "0"),
            "breached_count": _get(run, "breached_count", "0"),
            "insufficient_evidence_count": _get(run, "insufficient_evidence_count", "0"),
        },
        "new_breaches_bucket": _get(run, "breached_bucket", "none"),
        "recoveries": _get(trend, "direction", "unchanged"),
        "stale_evidence_count": _get(run, "insufficient_evidence_count", "0"),
        "active_exceptions": _get(exceptions, "active_count", "0"),
        "remediation_overdue": _get(remediation, "overdue_count", "0"),
        "proof_status": _get(proof, "proof_status", "unknown"),
        "limitations": ["report_is_source_free_no_fabricated_savings_or_roi"],
        "reason_codes": ["CONTRACT_RUN_READY"],
    }
    report["artifact_hash"] = hash_obj({k: v for k, v in report.items() if k != "artifact_hash"})
    if find_forbidden_keys(report):
        report["reason_codes"] = ["CONTRACT_PRIVACY_VIOLATION"]
    return report


def build_executive(*, run: object, trend: object = None, escalation: object = None,
                    label: str = "local_demo") -> dict[str, object]:
    """Build a source-free executive report."""
    report: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "period_bucket": "monthly",
        "assurance_posture": _get(run, "contract_status"),
        "material_change": _get(trend, "direction", "unchanged"),
        "highest_priority_gap_bucket": _get(run, "breached_bucket", "none"),
        "scope_coverage_bucket": "partial",
        "remediation_progress_bucket": "in_progress",
        "recommended_executive_action": _get(escalation, "recommendation", "review"),
        "limitations": [
            "executive_report_is_source_free",
            "no_fabricated_savings_roi_or_incident_prevention",
        ],
        "reason_codes": ["CONTRACT_RUN_READY"],
    }
    report["artifact_hash"] = hash_obj({k: v for k, v in report.items() if k != "artifact_hash"})
    if find_forbidden_keys(report):
        report["reason_codes"] = ["CONTRACT_PRIVACY_VIOLATION"]
    return report


def build_qbr(*, baseline: object = None, run: object, trend: object = None,
              renewal: object = None, label: str = "local_demo") -> dict[str, object]:
    """Build a source-free quarterly business review."""
    report: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "period_bucket": "quarterly",
        "starting_baseline_hash": _get(baseline, "baseline_hash", "none"),
        "current_contract_status": _get(run, "contract_status"),
        "trend_direction": _get(trend, "direction", "unchanged"),
        "control_improvement_categories": (
            cast("dict[str, object]", trend).get("trend_categories", [])
            if isinstance(trend, dict) else []),
        "remaining_gap_bucket": _get(run, "breached_bucket", "none"),
        "evidence_coverage_bucket": "partial",
        "renewal_state": _get(renewal, "renewal_state", "needs_review"),
        "limitations": [
            "qbr_is_source_free",
            "no_fabricated_savings_roi_or_incident_prevention",
        ],
        "reason_codes": ["CONTRACT_RUN_READY"],
    }
    report["artifact_hash"] = hash_obj({k: v for k, v in report.items() if k != "artifact_hash"})
    if find_forbidden_keys(report):
        report["reason_codes"] = ["CONTRACT_PRIVACY_VIOLATION"]
    return report


def render_html(report: object, *, title: str = "CodeTrials assurance report") -> str:
    data = cast("dict[str, object]", report) if isinstance(report, dict) else {}
    rows = "".join(
        f"<tr><td>{html.escape(str(k))}</td>"
        f"<td><code>{html.escape(str(v))}</code></td></tr>"
        for k, v in data.items()
        if k not in ("objective_summary", "control_improvement_categories", "limitations",
                     "reason_codes") and not isinstance(v, (dict, list)))
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<title>{html.escape(title)}</title></head><body>"
        f"<h1>{html.escape(title)}</h1>"
        "<table border='1' cellpadding='6'><tr><th>Field</th><th>Value</th></tr>"
        f"{rows}</table>"
        "<p><em>Source-free: categories, buckets, counts, hashes, and signatures only. local_demo. "
        "No fabricated savings, ROI, or incident-prevention claims.</em></p>"
        "</body></html>\n"
    )


def render_markdown(report: object, *, title: str = "CodeTrials assurance report") -> str:
    data = cast("dict[str, object]", report) if isinstance(report, dict) else {}
    lines = [f"# {title}", ""]
    for key, value in data.items():
        if isinstance(value, (dict, list)):
            continue
        lines.append(f"- {key}: `{value}`")
    lines.extend(["", "_Source-free; no fabricated savings, ROI, or incident-prevention claims._"])
    return "\n".join(lines) + "\n"
