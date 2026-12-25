"""Buyer-ready Trust report (Phase 23).

Renders an executive/security-review report (HTML/markdown) from the trust artifacts. Readable by a
CISO/platform/legal/compliance audience; includes gaps, remediation, and proof verification.
Public-safe: categories, buckets, hashes, and reason codes only. Not a certification or compliance
attestation.
"""

from __future__ import annotations

import html
from typing import cast

from codetrials.trust.common import find_forbidden_keys

REPORT_SECTIONS: tuple[str, ...] = (
    "executive_summary",
    "agent_governance_inventory",
    "control_coverage",
    "framework_mapping",
    "evidence_freshness",
    "trust_score",
    "governance_gaps",
    "remediation_roadmap",
    "questionnaire_summary",
    "trust_center_summary",
    "audit_package_summary",
    "limitations",
    "proof_verification",
    "recommended_next_steps",
)


def build_report_data(artifacts: dict[str, object]) -> dict[str, object]:
    """Assemble public-safe report data from the trust artifacts."""
    index = cast("dict[str, object]", artifacts.get("evidence-index.json", {}) or {})
    inventory = cast("dict[str, object]", artifacts.get("governance-inventory.json", {}) or {})
    evaluation = cast("dict[str, object]", artifacts.get("control-evaluation.json", {}) or {})
    framework = cast("dict[str, object]", artifacts.get("framework-map.json", {}) or {})
    freshness = cast("dict[str, object]", artifacts.get("evidence-freshness.json", {}) or {})
    score = cast("dict[str, object]", artifacts.get("trust-score.json", {}) or {})
    gaps = cast("dict[str, object]", artifacts.get("gap-analysis.json", {}) or {})
    questionnaire = cast("dict[str, object]", artifacts.get("questionnaire-answers-json", {}) or {})
    proof_raw = artifacts.get("trust-proof.json")

    proof_valid = False
    if isinstance(proof_raw, dict):
        from codetrials.trust.proof import proof_from_dict, verify_proof

        proof_valid = verify_proof(proof_from_dict(cast("dict[str, object]", proof_raw)))

    gap_categories = sorted({
        str(g.get("gap_category"))
        for g in cast("list[dict[str, object]]", gaps.get("gaps", []) or [])})

    data: dict[str, object] = {
        "schema_version": "1.0",
        "kind": "trust_report",
        "evidence_count": index.get("evidence_count", 0),
        "valid_proofs": index.get("valid_proofs", 0),
        "inventory_present": inventory.get("present_count", 0),
        "inventory_total": inventory.get("category_count", 0),
        "control_status_counts": evaluation.get("status_counts", {}),
        "framework_id": framework.get("framework_id", "unknown"),
        "framework_state": framework.get("state", "unknown"),
        "evidence_freshness": freshness.get("overall_bucket", "unknown"),
        "trust_score_bucket": score.get("overall_bucket", "unknown"),
        "trust_score_confidence": score.get("confidence", "low"),
        "gap_count": gaps.get("gap_count", 0),
        "gap_categories": gap_categories,
        "questionnaire_supported": questionnaire.get("supported", 0),
        "questionnaire_unsupported": questionnaire.get("unsupported", 0),
        "limitations": [
            "This report reflects local, evidence-backed governance signals.",
            "It is not a certification, audit, or compliance attestation.",
            "Framework mappings are readiness signals, not conformance claims.",
        ],
        "proof_valid": proof_valid,
    }
    return data


def render_markdown(data: dict[str, object]) -> str:
    gap_categories = cast("list[object]", data.get("gap_categories", []) or [])
    lines = [
        "# CodeTrials AI Agent Governance Report",
        "",
        "## Executive summary",
        "",
        f"- Evidence indexed: {data.get('evidence_count')} "
        f"({data.get('valid_proofs')} valid proof(s))",
        f"- Governance inventory: {data.get('inventory_present')}/{data.get('inventory_total')} "
        "categories present",
        f"- Trust score: **{data.get('trust_score_bucket')}** "
        f"(confidence {data.get('trust_score_confidence')})",
        f"- Framework: {data.get('framework_id')} — {data.get('framework_state')}",
        f"- Evidence freshness: {data.get('evidence_freshness')}",
        f"- Governance gaps: {data.get('gap_count')}",
        f"- Proof verification: {'valid' if data.get('proof_valid') else 'not verified'}",
        "",
        "## Governance gaps",
        "",
    ]
    if gap_categories:
        lines.extend(f"- {c}" for c in gap_categories)
    else:
        lines.append("- none")
    lines.extend([
        "",
        "## Recommended next steps",
        "",
        "- Remediate high-severity gaps first (see the remediation roadmap).",
        "- Refresh any stale evidence and re-run the relevant proofs.",
        "- Generate a customer-facing Trust Center for security reviews.",
        "",
        "## Limitations",
        "",
    ])
    lines.extend(f"- {x}" for x in cast("list[object]", data.get("limitations", []) or []))
    lines.append("")
    return "\n".join(lines) + "\n"


def render_html(data: dict[str, object]) -> str:
    rows = "".join(
        f"<tr><td>{html.escape(str(k))}</td><td>{html.escape(str(v))}</td></tr>"
        for k, v in data.items() if not isinstance(v, list))
    gaps = "".join(
        f"<li>{html.escape(str(g))}</li>"
        for g in cast("list[object]", data.get("gap_categories", []) or [])) or "<li>none</li>"
    lim = "".join(
        f"<li>{html.escape(str(x))}</li>"
        for x in cast("list[object]", data.get("limitations", []) or []))
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials AI Agent Governance Report</title></head><body>"
        "<h1>CodeTrials AI Agent Governance Report</h1>"
        f"<table border='1' cellpadding='6'>{rows}</table>"
        f"<h2>Governance gaps</h2><ul>{gaps}</ul>"
        f"<h2>Limitations</h2><ul>{lim}</ul>"
        "<p><em>Public-safe. Not a certification, audit, or compliance attestation.</em></p>"
        "</body></html>\n")


def report_is_safe(data: dict[str, object]) -> bool:
    return find_forbidden_keys(data) == []
