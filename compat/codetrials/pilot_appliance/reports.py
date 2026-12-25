"""Buyer-ready assessment reports (Phase 16).

Generates a polished, source-free paid-assessment report and executive summary in HTML and Markdown.
Reports read like a paid deliverable while carrying categories, buckets, hashes, and signatures only
— no source, names, URLs, identities, or fabricated customer/revenue/compliance/ROI claims.
"""

from __future__ import annotations

import html
from typing import cast

from codetrials.pilot_appliance.common import find_forbidden_keys, hash_obj

SCHEMA_VERSION = "1.0"


def _get(payload: object, key: str, default: str = "unknown") -> str:
    if isinstance(payload, dict):
        value = cast("dict[str, object]", payload).get(key)
        if value is not None and not isinstance(value, (dict, list)):
            return str(value)
    return default


def build_report(
    *,
    scope: object = None,
    connection_plan: object = None,
    run: object = None,
    findings: object = None,
    roadmap: object = None,
    proof: object = None,
    label: str = "local_demo",
) -> dict[str, object]:
    """Build a source-free assessment report model."""
    finding_list = _finding_list(findings)
    by_category: dict[str, int] = {}
    for finding in finding_list:
        cat = str(finding.get("finding_category", "unknown"))
        by_category[cat] = by_category.get(cat, 0) + 1
    top_risks = sorted(
        finding_list, key=lambda f: -_rank(str(f.get("priority_bucket", "low"))))[:5]

    report: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "title": "CodeTrials AI Coding Agent Security Assessment",
        "executive_summary": (
            "A source-free assessment of AI coding-agent risk across GitHub/CI, MCP tools, agent "
            "identity, agentic changes, exposure, continuous controls, and evidence routing. "
            "Findings, remediation, and a signed proof are provided without exposing source code, "
            "prompts, logs, diffs, repo names, URLs, secrets, or identities."),
        "scope_summary": {
            "assessment_hash": _get(scope, "assessment_hash"),
            "deployment_mode_bucket": _get(scope, "deployment_mode_bucket"),
            "privacy_profile": _get(scope, "privacy_profile", "source_free"),
        },
        "methodology": (
            "CodeTrials orchestrates the existing v3.x proof systems (Change Assurance, Live "
            "GitHub/CI, MCP Trust, Identity, Exposure, Control Tower, Evidence Router). It is not "
            "a new detection engine."),
        "what_collected": [
            "source-free categories, buckets, and artifact hashes",
            "signed proofs from each subsystem",
        ],
        "what_refused_to_collect": [
            "source code, diffs, prompts, completions, logs, traces",
            "repo/branch/org names, URLs, emails, usernames, secrets, tokens",
        ],
        "connection_status": {
            "state": _get(connection_plan, "state"),
            "required_missing_count": _get(connection_plan, "required_missing_count", "0"),
        },
        "run_status": {
            "state": _get(run, "state"),
            "modules_ran": _get(run, "modules_ran", "0"),
        },
        "top_risks": [
            {"finding_hash": str(f.get("finding_hash", "unknown")),
             "finding_category": str(f.get("finding_category", "unknown")),
             "priority_bucket": str(f.get("priority_bucket", "low"))}
            for f in top_risks],
        "findings_by_category": by_category,
        "remediation_roadmap_hash": _get(roadmap, "remediation_roadmap_hash"),
        "proof_status": _get(proof, "proof_status"),
        "proof_signature": _get(proof, "proof_signature"),
        "limitations": [
            "report_is_source_free",
            "no_fabricated_customer_revenue_compliance_or_roi_claims",
        ],
        "next_step": "continuous_monitoring_pilot",
        "reason_codes": ["ASSESSMENT_REPORT_READY"],
    }
    report["artifact_hash"] = hash_obj({k: v for k, v in report.items() if k != "artifact_hash"})
    if find_forbidden_keys(report):
        report["reason_codes"] = ["PILOT_PRIVACY_VIOLATION"]
    return report


def build_executive_summary(report: object, *, label: str = "local_demo") -> dict[str, object]:
    """Build a concise executive summary model from the full report."""
    data = cast("dict[str, object]", report) if isinstance(report, dict) else {}
    summary: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "title": "Executive summary — AI Coding Agent Security Assessment",
        "headline": str(data.get("executive_summary", "")),
        "proof_status": data.get("proof_status", "unknown"),
        "top_risks": data.get("top_risks", []),
        "next_step": data.get("next_step", "continuous_monitoring_pilot"),
        "limitations": [
            "executive_summary_is_source_free",
            "no_fabricated_roi_or_compliance_claims",
        ],
        "reason_codes": ["ASSESSMENT_REPORT_READY"],
    }
    summary["artifact_hash"] = hash_obj(
        {k: v for k, v in summary.items() if k != "artifact_hash"})
    return summary


def render_markdown(report: object) -> str:
    data = cast("dict[str, object]", report) if isinstance(report, dict) else {}
    scope = cast("dict[str, object]", data.get("scope_summary", {}))
    lines = [
        f"# {data.get('title', 'CodeTrials AI Coding Agent Security Assessment')}",
        "",
        "## Executive summary",
        str(data.get("executive_summary", "")),
        "",
        "## Assessment scope",
        f"- Assessment hash: `{scope.get('assessment_hash', 'unknown')}`",
        f"- Deployment: `{scope.get('deployment_mode_bucket', 'unknown')}`",
        f"- Privacy: `{scope.get('privacy_profile', 'source_free')}`",
        "",
        "## Methodology",
        str(data.get("methodology", "")),
        "",
        "## What CodeTrials collected",
        *[f"- {item}" for item in cast("list[str]", data.get("what_collected", []))],
        "",
        "## What CodeTrials refused to collect",
        *[f"- {item}" for item in cast("list[str]", data.get("what_refused_to_collect", []))],
        "",
        "## Top risks",
    ]
    top = cast("list[object]", data.get("top_risks", []))
    if not top:
        lines.append("- _No findings._")
    for risk in top:
        entry = cast("dict[str, object]", risk)
        lines.append(
            f"- `{entry.get('finding_category', 'unknown')}` "
            f"(priority `{entry.get('priority_bucket', 'low')}`, "
            f"finding `{str(entry.get('finding_hash', 'unknown'))[:16]}`)")
    lines.extend([
        "",
        "## Proof verification",
        f"- Status: `{data.get('proof_status', 'unknown')}`",
        "",
        "## Limitations",
        *[f"- {item}" for item in cast("list[str]", data.get("limitations", []))],
        "",
        "## Next step",
        f"- {data.get('next_step', 'continuous_monitoring_pilot')}",
        "",
    ])
    return "\n".join(lines) + "\n"


def render_html(report: object) -> str:
    data = cast("dict[str, object]", report) if isinstance(report, dict) else {}
    top = cast("list[object]", data.get("top_risks", []))
    risk_rows = "".join(
        f"<li><code>{html.escape(str(cast('dict[str, object]', r).get('finding_category')))}"
        f"</code> — priority <code>"
        f"{html.escape(str(cast('dict[str, object]', r).get('priority_bucket')))}</code></li>"
        for r in top) or "<li>No findings.</li>"
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials AI Coding Agent Security Assessment</title></head><body>"
        f"<h1>{html.escape(str(data.get('title', 'CodeTrials Assessment')))}</h1>"
        f"<p>{html.escape(str(data.get('executive_summary', '')))}</p>"
        "<h2>Methodology</h2>"
        f"<p>{html.escape(str(data.get('methodology', '')))}</p>"
        "<h2>Top risks</h2>"
        f"<ul>{risk_rows}</ul>"
        "<h2>Proof verification</h2>"
        f"<p>Status: <code>{html.escape(str(data.get('proof_status', 'unknown')))}</code></p>"
        "<p><em>Source-free: categories, buckets, hashes, and signatures only. local_demo. "
        "No fabricated customer, revenue, compliance, or ROI claims.</em></p>"
        "<h2>Next step</h2>"
        f"<p><code>{html.escape(str(data.get('next_step', 'continuous_monitoring_pilot')))}"
        "</code></p></body></html>\n"
    )


def render_executive_html(summary: object) -> str:
    data = cast("dict[str, object]", summary) if isinstance(summary, dict) else {}
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Executive summary — AI Coding Agent Security Assessment</title></head><body>"
        f"<h1>{html.escape(str(data.get('title', 'Executive summary')))}</h1>"
        f"<p>{html.escape(str(data.get('headline', '')))}</p>"
        f"<p>Proof status: <code>{html.escape(str(data.get('proof_status', 'unknown')))}</code></p>"
        f"<p>Next step: <code>{html.escape(str(data.get('next_step', '')))}</code></p>"
        "<p><em>Source-free. local_demo. No fabricated ROI or compliance claims.</em></p>"
        "</body></html>\n"
    )


def render_executive_markdown(summary: object) -> str:
    data = cast("dict[str, object]", summary) if isinstance(summary, dict) else {}
    return (
        f"# {data.get('title', 'Executive summary')}\n\n"
        f"{data.get('headline', '')}\n\n"
        f"- Proof status: `{data.get('proof_status', 'unknown')}`\n"
        f"- Next step: `{data.get('next_step', 'continuous_monitoring_pilot')}`\n\n"
        "_Source-free. local_demo. No fabricated ROI or compliance claims._\n"
    )


def _rank(bucket: str) -> int:
    return {"low": 1, "medium": 2, "high": 3, "critical": 4}.get(bucket, 0)


def _finding_list(findings: object) -> list[dict[str, object]]:
    if isinstance(findings, dict):
        items = cast("dict[str, object]", findings).get("findings", [])
        if isinstance(items, list):
            return [cast("dict[str, object]", f) for f in cast("list[object]", items)
                    if isinstance(f, dict)]
    return []
