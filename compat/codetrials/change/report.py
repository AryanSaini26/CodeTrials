"""Change assurance report (Phase 12).

Renders a buyer/dev-facing report (HTML or Markdown) of the change assurance decision. Public-safe:
categories, buckets, hashes, and reason codes only. Readable by AppSec/platform/dev-productivity
buyers.
"""

from __future__ import annotations

import html
from typing import cast

REPORT_SECTIONS: tuple[str, ...] = (
    "executive_summary",
    "change_summary",
    "scanner_evidence_summary",
    "agentic_context_summary",
    "mcp_tool_context",
    "coactive_change_risk",
    "policy_decision",
    "evidence_bundle",
    "provenance_export",
    "proof_verification",
    "recommendation",
    "limitations",
    "next_actions",
)

_LIMITATIONS = (
    "Local demo / fixture data only; labeled local_demo. Not production or customer data.",
    "Source-free: no code, diffs, prompts, logs, paths, repo names, URLs, or secrets.",
    "CodeTrials records external scanner status as evidence; it does not run or replace scanners.",
    "No confirmed vulnerabilities are claimed unless a fixture explicitly represents them.",
)

_NEXT_ACTIONS = {
    "approve_with_evidence": "Merge with the signed evidence attached to the PR.",
    "require_human_review": "Route to a human reviewer with the linked evidence and proof.",
    "block_until_fixed": "Address the blocking signals, refresh scanner evidence, and re-run.",
    "insufficient_evidence": "Connect scanner evidence and agentic context, then re-evaluate.",
}


def build_report_data(artifacts: dict[str, object], *, proof_valid: bool | None = None,
                      ) -> dict[str, object]:
    record = cast("dict[str, object]", artifacts.get("change-record.json") or {})
    scanner = cast("dict[str, object]", artifacts.get("scanner-evidence.json") or {})
    context = cast("dict[str, object]", artifacts.get("agentic-context.json") or {})
    conflicts = cast("dict[str, object]", artifacts.get("coactive-change-risk.json") or {})
    policy = cast("dict[str, object]", artifacts.get("change-policy-decision.json") or {})
    bundle = cast("dict[str, object]", artifacts.get("change-evidence-bundle.json") or {})
    provenance = cast("dict[str, object]", artifacts.get("agentic-change-provenance.json") or {})

    recommendation = str(policy.get("recommendation", "insufficient_evidence"))
    return {
        "executive_summary": (
            "CodeTrials assessed an AI-agent-authored change by combining external scanner status "
            "with agent/tool/MCP context, ADR/Trust/Gateway evidence, co-active change risk, and a "
            "signed proof — without storing any source code, diffs, or private data."),
        "change_summary": {
            "agent_category": str(record.get("agent_category", "unknown")),
            "change_type_category": str(record.get("change_type_category", "unknown")),
            "change_size_bucket": str(record.get("change_size_bucket", "unknown")),
            "ci_status_bucket": str(record.get("ci_status_bucket", "unknown")),
        },
        "scanner_evidence_summary": {
            "overall_status": str(scanner.get("overall_status_bucket", "missing")),
            "highest_severity": str(scanner.get("highest_severity_bucket", "unknown")),
            "scanner_count": scanner.get("scanner_count", 0),
        },
        "agentic_context_summary": {
            "linked_area_count": context.get("linked_area_count", 0),
            "gateway_decision": str(context.get("gateway_decision_bucket", "unknown")),
            "adr_detection": str(context.get("adr_detection_bucket", "unknown")),
            "trust_gap": str(context.get("trust_gap_bucket", "unknown")),
        },
        "mcp_tool_context": {
            "mcp_posture": str(context.get("mcp_posture_bucket", "unknown")),
            "tool_categories": context.get("tool_categories", []),
            "permission_categories": context.get("permission_categories", []),
        },
        "coactive_change_risk": {
            "present": bool(conflicts.get("coactive_changes_present", False)),
            "overall": str(conflicts.get("overall_conflict_risk_bucket", "low")),
        },
        "policy_decision": {
            "recommendation": recommendation,
            "decision_state": str(policy.get("decision_state", "change_insufficient_evidence")),
            "confidence": str(policy.get("confidence_bucket", "low")),
        },
        "evidence_bundle": {
            "linked_proofs": bundle.get("linked_proof_hashes", []),
            "warnings": bundle.get("warnings", []),
        },
        "provenance_export": {
            "predicateType": str(provenance.get("predicateType", "unknown")),
            "slsa_certified": provenance.get("slsa_certified", False),
        },
        "proof_verification": {"valid": proof_valid},
        "recommendation": recommendation,
        "limitations": list(_LIMITATIONS),
        "next_actions": [_NEXT_ACTIONS.get(recommendation, "Re-evaluate with more evidence.")],
    }


def render_markdown(data: dict[str, object]) -> str:
    policy = cast("dict[str, object]", data.get("policy_decision", {}))
    scanner = cast("dict[str, object]", data.get("scanner_evidence_summary", {}))
    lines = [
        "# CodeTrials change assurance report",
        "",
        str(data.get("executive_summary", "")),
        "",
        f"## Recommendation: {data.get('recommendation', 'unknown')}",
        f"- decision state: {policy.get('decision_state', 'unknown')}",
        f"- confidence: {policy.get('confidence', 'unknown')}",
        "",
        "## Scanner evidence",
        f"- overall: {scanner.get('overall_status', 'missing')}",
        f"- highest severity: {scanner.get('highest_severity', 'unknown')}",
        "",
        "## Proof verification",
        f"- valid: {cast('dict[str, object]', data.get('proof_verification', {})).get('valid')}",
        "",
        "## Limitations",
    ]
    for item in cast("list[str]", data.get("limitations", [])):
        lines.append(f"- {item}")
    lines.extend(("", "## Next actions"))
    for item in cast("list[str]", data.get("next_actions", [])):
        lines.append(f"- {item}")
    lines.append("")
    return "\n".join(lines) + "\n"


def render_html(data: dict[str, object]) -> str:
    policy = cast("dict[str, object]", data.get("policy_decision", {}))
    scanner = cast("dict[str, object]", data.get("scanner_evidence_summary", {}))
    proof = cast("dict[str, object]", data.get("proof_verification", {}))
    limitations = "".join(
        f"<li>{html.escape(item)}</li>" for item in cast("list[str]", data.get("limitations", [])))
    actions = "".join(
        f"<li>{html.escape(item)}</li>" for item in cast("list[str]", data.get("next_actions", [])))
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials change assurance report</title></head><body>"
        "<h1>CodeTrials change assurance report</h1>"
        f"<p>{html.escape(str(data.get('executive_summary', '')))}</p>"
        f"<h2>Recommendation: {html.escape(str(data.get('recommendation', 'unknown')))}</h2>"
        f"<p>decision {html.escape(str(policy.get('decision_state', 'unknown')))}, confidence "
        f"{html.escape(str(policy.get('confidence', 'unknown')))}</p>"
        f"<h2>Scanner evidence</h2><p>overall "
        f"{html.escape(str(scanner.get('overall_status', 'missing')))}, highest severity "
        f"{html.escape(str(scanner.get('highest_severity', 'unknown')))}</p>"
        f"<h2>Proof verification</h2><p>valid: {proof.get('valid')}</p>"
        f"<h2>Limitations</h2><ul>{limitations}</ul>"
        f"<h2>Next actions</h2><ul>{actions}</ul>"
        "<p><em>Source-free, local demo. Complements scanners; it does not run or replace them. "
        "Categories, buckets, hashes, and reason codes only.</em></p></body></html>\n"
    )
