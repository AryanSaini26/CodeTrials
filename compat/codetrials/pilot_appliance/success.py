"""Pilot success metrics and renewal proposal (Phase 18).

Honest, bucketed pilot success measurement and a continuous-monitoring renewal proposal. There is no
fake ROI, no exact money saved, and no customer claims — metrics are buckets with limitations. The
renewal proposal describes the path from assessment to continuous monitoring in source-free terms.
"""

from __future__ import annotations

import html
from typing import cast

from codetrials.pilot_appliance.common import find_forbidden_keys, hash_obj
from codetrials.pilot_appliance.reasons import count_bucket, risk_rank

SCHEMA_VERSION = "1.0"

_METRIC_NAMES: tuple[str, ...] = (
    "agentic_changes_reviewed_bucket",
    "critical_findings_bucket",
    "control_failures_bucket",
    "untrusted_mcp_tools_bucket",
    "stale_authorizations_bucket",
    "exposure_paths_bucket",
    "exposure_paths_reduced_bucket",
    "proof_coverage_bucket",
    "evidence_connected_bucket",
    "findings_reviewed_bucket",
    "remediation_status_bucket",
    "time_to_triage_bucket",
    "renewal_signal_bucket",
)


def build_success_metrics(
    *,
    findings: object = None,
    review_summary: object = None,
    connection_plan: object = None,
    run: object = None,
    proof: object = None,
    label: str = "local_demo",
) -> dict[str, object]:
    """Build source-free, bucketed pilot success metrics (no fake ROI)."""
    finding_list = _finding_list(findings)
    critical = sum(1 for f in finding_list if str(f.get("severity_bucket")) == "critical")
    control_failures = sum(
        1 for f in finding_list if str(f.get("finding_category")) == "control_failure")
    untrusted = sum(
        1 for f in finding_list if str(f.get("finding_category")) == "untrusted_mcp_tool")
    stale = sum(
        1 for f in finding_list if str(f.get("finding_category")) == "stale_authorization")
    exposure = sum(
        1 for f in finding_list if str(f.get("finding_category")) == "critical_exposure_path")
    reviewed = _int(review_summary, "reviewed_count")
    connected = _int(connection_plan, "connector_count") - _int(
        connection_plan, "required_missing_count") - _int(connection_plan, "optional_missing_count")
    proof_valid = str(_get(proof, "proof_status")) == "assessment_proof_valid"

    metrics: dict[str, object] = {
        "agentic_changes_reviewed_bucket": count_bucket(reviewed),
        "critical_findings_bucket": count_bucket(critical),
        "control_failures_bucket": count_bucket(control_failures),
        "untrusted_mcp_tools_bucket": count_bucket(untrusted),
        "stale_authorizations_bucket": count_bucket(stale),
        "exposure_paths_bucket": count_bucket(exposure),
        "exposure_paths_reduced_bucket": "none",
        "proof_coverage_bucket": "high" if proof_valid else "partial",
        "evidence_connected_bucket": count_bucket(max(connected, 0)),
        "findings_reviewed_bucket": count_bucket(reviewed),
        "remediation_status_bucket": "in_progress" if finding_list else "not_started",
        "time_to_triage_bucket": "within_pilot_window",
        "renewal_signal_bucket": _renewal_signal(finding_list, proof_valid),
    }
    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "success_state": _success_state(run, finding_list, reviewed, proof_valid),
        "metrics": metrics,
        "reason_codes": ["ASSESSMENT_SUCCESS_SUMMARY_READY"],
        "limitations": [
            "metrics_are_source_free_buckets_only",
            "no_fake_roi_exact_money_saved_or_customer_claims",
        ],
    }
    result["success_metrics_hash"] = hash_obj(
        {k: v for k, v in result.items() if k != "success_metrics_hash"})
    if find_forbidden_keys(result):
        result["reason_codes"] = ["PILOT_PRIVACY_VIOLATION"]
    return result


def _renewal_signal(finding_list: list[dict[str, object]], proof_valid: bool) -> str:
    if not proof_valid:
        return "weak"
    worst = max((str(f.get("priority_bucket", "low")) for f in finding_list),
                key=risk_rank, default="low")
    if worst in ("critical", "high"):
        return "strong"
    if finding_list:
        return "moderate"
    return "weak"


def _success_state(
    run: object, finding_list: list[dict[str, object]], reviewed: int, proof_valid: bool,
) -> str:
    run_state = _get(run, "state")
    if run_state not in ("assessment_complete", "assessment_needs_review"):
        return "configured"
    if not finding_list:
        return "assessment_run"
    if reviewed > 0 and proof_valid:
        return "renewal_candidate"
    if reviewed > 0:
        return "findings_reviewed"
    return "assessment_run"


def build_renewal_proposal(metrics: object, *, label: str = "local_demo") -> str:
    """Render a source-free continuous-monitoring renewal proposal (markdown)."""
    data = cast("dict[str, object]", metrics) if isinstance(metrics, dict) else {}
    buckets = cast("dict[str, object]", data.get("metrics", {}))
    signal = str(buckets.get("renewal_signal_bucket", "unknown"))
    lines = [
        "# Continuous monitoring — renewal proposal",
        "",
        "The assessment established a source-free baseline of AI coding-agent risk. Continuous "
        "monitoring (the Control Tower) keeps that baseline current: it re-snapshots posture, "
        "detects drift, validates controls, and produces signed continuous evidence.",
        "",
        "## What the pilot showed (source-free buckets)",
        f"- Critical findings: `{buckets.get('critical_findings_bucket', 'none')}`",
        f"- Control failures: `{buckets.get('control_failures_bucket', 'none')}`",
        f"- Proof coverage: `{buckets.get('proof_coverage_bucket', 'partial')}`",
        f"- Findings reviewed: `{buckets.get('findings_reviewed_bucket', 'none')}`",
        f"- Renewal signal: `{signal}`",
        "",
        "## Proposed continuous monitoring",
        "- Weekly source-free posture snapshots and risk-drift detection.",
        "- Continuous control validation and policy SLO tracking.",
        "- Signed continuous evidence and buyer-ready digests.",
        "- Evidence routing into your existing SIEM/ticketing/ChatOps workflows (preview-first).",
        "",
        "## Boundaries",
        "- Source-free: categories, buckets, and hashes only.",
        "- No fabricated ROI, exact money saved, revenue, customer, or compliance claims.",
        "",
        f"<!-- reason_code: ASSESSMENT_RENEWAL_PROPOSAL_READY label: {label} -->",
    ]
    return "\n".join(lines) + "\n"


def render_success_html(metrics: object) -> str:
    data = cast("dict[str, object]", metrics) if isinstance(metrics, dict) else {}
    buckets = cast("dict[str, object]", data.get("metrics", {}))
    rows = "".join(
        f"<tr><td>{html.escape(name)}</td>"
        f"<td><code>{html.escape(str(buckets.get(name, 'unknown')))}</code></td></tr>"
        for name in _METRIC_NAMES)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Pilot success summary</title></head><body>"
        "<h1>Pilot success summary</h1>"
        f"<p>Success state: <code>{html.escape(str(data.get('success_state', 'unknown')))}"
        "</code></p>"
        "<table border='1' cellpadding='6'><tr><th>Metric</th><th>Bucket</th></tr>"
        f"{rows}</table>"
        "<p><em>Source-free buckets only. local_demo. No fabricated ROI, revenue, or compliance "
        "claims.</em></p></body></html>\n"
    )


def _finding_list(findings: object) -> list[dict[str, object]]:
    if isinstance(findings, dict):
        items = cast("dict[str, object]", findings).get("findings", [])
        if isinstance(items, list):
            return [cast("dict[str, object]", f) for f in cast("list[object]", items)
                    if isinstance(f, dict)]
    return []


def _get(payload: object, key: str, default: str = "unknown") -> str:
    if isinstance(payload, dict):
        value = cast("dict[str, object]", payload).get(key)
        if value is not None and not isinstance(value, (dict, list)):
            return str(value)
    return default


def _int(payload: object, key: str) -> int:
    try:
        return int(_get(payload, key, "0"))
    except (TypeError, ValueError):
        return 0
