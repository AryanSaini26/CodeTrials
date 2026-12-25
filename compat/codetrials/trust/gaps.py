"""Trust gap analysis (Phase 13).

Finds governance gaps from the control evaluation, inventory, and freshness. Each gap has a
severity, affected-scope bucket, framework references, missing-evidence summary, recommended
remediation, and
reason codes. Public-safe: categories and buckets only.
"""

from __future__ import annotations

from typing import cast

from codetrials.trust.common import find_forbidden_keys, hash_obj, make_id

SCHEMA_VERSION = "1.0"

# Control id -> (gap category, severity, remediation command hint).
_CONTROL_GAP: dict[str, tuple[str, str, str]] = {
    "agent_inventory_control": (
        "missing_agent_inventory", "high", "codetrials enterprise inventory build"),
    "agent_owner_control": (
        "missing_agent_owner", "medium", "assign agent owners in the enterprise inventory"),
    "mcp_attestation_control": (
        "missing_tool_attestation", "high", "codetrials gateway ... require attestation"),
    "mcp_auth_control": (
        "missing_mcp_auth_evidence", "high", "codetrials integrations mcp evaluate"),
    "credential_scope_control": (
        "missing_credential_policy", "high", "codetrials gateway ... scope credentials"),
    "credential_revocation_control": (
        "missing_credential_revocation_evidence", "high", "codetrials gateway ... revoke"),
    "dataflow_control": (
        "missing_dataflow_rule", "high", "codetrials gateway ... add dataflow rule"),
    "human_approval_control": (
        "missing_human_approval_tier", "high", "codetrials workgraph ... require approval"),
    "skillchain_signature_control": (
        "missing_skillchain_signature", "high", "codetrials skillchain ... sign packages"),
    "redteam_validation_control": (
        "missing_redteam_validation", "high", "codetrials redteam run ..."),
    "adr_monitoring_control": (
        "missing_adr_monitoring", "high", "codetrials adr detect"),
    "incident_response_control": (
        "missing_incident_response_evidence", "medium", "codetrials adr incidents build"),
    "audit_log_integrity_control": (
        "missing_audit_log_verification", "high", "codetrials enterprise audit-log verify"),
    "proof_verification_control": (
        "missing_proof_verification", "high", "codetrials <area> proof verify"),
}

# Gap category -> the framework categories it affects.
_GAP_FRAMEWORKS: dict[str, tuple[str, ...]] = {
    "missing_agent_inventory": ("iso_42001", "nist_ai_rmf"),
    "missing_tool_attestation": ("owasp_llm_agentic_risks", "soc2_ai_agent_controls"),
    "missing_credential_policy": ("soc2_ai_agent_controls", "eu_ai_act_readiness"),
    "missing_dataflow_rule": ("eu_ai_act_readiness", "privacy_review"),
    "missing_human_approval_tier": ("iso_42001", "eu_ai_act_readiness"),
    "missing_redteam_validation": ("nist_ai_rmf", "vendor_risk"),
    "missing_adr_monitoring": ("nist_ai_rmf", "soc2_ai_agent_controls"),
    "missing_audit_log_verification": ("iso_42001", "soc2_ai_agent_controls"),
    "missing_proof_verification": ("iso_42001", "customer_security_review"),
    "stale_evidence": ("iso_42001",),
    "unknown_assets": ("iso_42001", "nist_ai_rmf"),
}


def analyze_gaps(
    evaluation: dict[str, object],
    *,
    inventory: dict[str, object] | None = None,
    freshness: dict[str, object] | None = None,
) -> dict[str, object]:
    """Analyze governance gaps from control evaluation, inventory, and freshness."""
    gaps: list[dict[str, object]] = []
    for raw in cast("list[object]", evaluation.get("results", []) or []):
        if not isinstance(raw, dict):
            continue
        result = cast("dict[str, object]", raw)
        control_id = str(result.get("control_id"))
        status = str(result.get("status"))
        if status not in ("missing", "partial"):
            continue
        spec = _CONTROL_GAP.get(control_id)
        if spec is None:
            continue
        category, severity, remediation = spec
        gaps.append({
            "gap_id": make_id("cttrustgap", {"control": control_id}),
            "gap_category": category,
            "control_id": control_id,
            "severity": severity if status == "missing" else "medium",
            "affected_scope_bucket": "broad" if severity == "high" else "narrow",
            "framework_references": list(_GAP_FRAMEWORKS.get(category, ())),
            "missing_evidence": f"{control_id} lacks satisfying evidence",
            "recommended_remediation": remediation,
            "reason_codes": ["TRUST_CONTROL_GAP", "TRUST_EVIDENCE_MISSING"],
        })

    # Stale evidence gap.
    stale_ids = cast("list[object]", (freshness or {}).get("stale_evidence_ids", []) or [])
    if freshness is not None and stale_ids:
        gaps.append({
            "gap_id": make_id("cttrustgap", {"category": "stale_evidence"}),
            "gap_category": "stale_evidence",
            "control_id": "evidence_freshness_control",
            "severity": "medium",
            "affected_scope_bucket": "narrow",
            "framework_references": list(_GAP_FRAMEWORKS["stale_evidence"]),
            "missing_evidence": "One or more evidence items are stale",
            "recommended_remediation": "Refresh stale evidence (re-run the relevant proofs).",
            "reason_codes": ["TRUST_EVIDENCE_STALE"],
        })

    # Unknown assets gap.
    if inventory is not None:
        for item in cast("list[dict[str, object]]", inventory.get("items", []) or []):
            if item.get("category") == "unknown" and item.get("present"):
                gaps.append({
                    "gap_id": make_id("cttrustgap", {"category": "unknown_assets"}),
                    "gap_category": "unknown_assets",
                    "control_id": "agent_inventory_control",
                    "severity": "medium",
                    "affected_scope_bucket": "broad",
                    "framework_references": list(_GAP_FRAMEWORKS["unknown_assets"]),
                    "missing_evidence": "Unknown assets present in inventory",
                    "recommended_remediation": "Classify unknown assets into categories.",
                    "reason_codes": ["TRUST_INVENTORY_PARTIAL"],
                })
                break

    severity_rank = {"low": 1, "medium": 2, "high": 3, "critical": 4}
    gaps.sort(key=lambda g: severity_rank.get(str(g["severity"]), 0), reverse=True)
    severity_counts: dict[str, int] = {}
    for gap in gaps:
        sev = str(gap["severity"])
        severity_counts[sev] = severity_counts.get(sev, 0) + 1

    analysis: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "trust_gap_analysis",
        "gap_count": len(gaps),
        "severity_counts": severity_counts,
        "gaps": gaps,
    }
    analysis["gap_hash"] = hash_obj(gaps)
    analysis["analysis_id"] = make_id("cttrustgaps", analysis["gap_hash"])
    if find_forbidden_keys(analysis):  # pragma: no cover - defensive
        analysis["gaps"] = []
        analysis["redaction_applied"] = True
    return analysis


def explain_gaps(analysis: dict[str, object]) -> dict[str, object]:
    gaps = cast("list[dict[str, object]]", analysis.get("gaps", []) or [])
    by_category: dict[str, int] = {}
    for gap in gaps:
        category = str(gap.get("gap_category"))
        by_category[category] = by_category.get(category, 0) + 1
    return {
        "gap_count": analysis.get("gap_count"),
        "severity_counts": analysis.get("severity_counts"),
        "by_category": by_category,
        "forbidden_keys": find_forbidden_keys(analysis),
    }


def render_gaps_html(analysis: dict[str, object]) -> str:
    import html

    gaps = cast("list[dict[str, object]]", analysis.get("gaps", []) or [])
    rows = "".join(
        f"<tr><td>{html.escape(str(g.get('gap_category')))}</td>"
        f"<td>{html.escape(str(g.get('severity')))}</td>"
        f"<td>{html.escape(str(g.get('recommended_remediation')))}</td></tr>"
        for g in gaps)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials governance gaps</title></head><body>"
        "<h1>AI-agent governance gaps</h1>"
        f"<p>{analysis.get('gap_count')} gap(s).</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Gap</th><th>Severity</th><th>Remediation</th></tr>"
        f"{rows}</table></body></html>\n")
