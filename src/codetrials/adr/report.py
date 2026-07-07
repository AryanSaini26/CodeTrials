"""ADR report (Phase 29).

Renders a buyer-ready ADR report (HTML + markdown) from the latest artifacts. Readable by
security/platform leaders: high-risk sessions, incidents, response plan/result, control gaps, and
proof verification. Public-safe: categories, buckets, hashes, and reason codes only.
"""

from __future__ import annotations

import html
from typing import cast

from codetrials.adr.common import find_forbidden_keys
from codetrials.adr.proof import proof_from_dict, verify_proof

REPORT_SECTIONS: tuple[str, ...] = (
    "executive_summary",
    "telemetry_sources",
    "agent_session_summary",
    "detection_summary",
    "high_risk_sessions",
    "incident_summary",
    "correlation_graph_summary",
    "risk_score",
    "investigation_timeline",
    "response_plan",
    "response_result",
    "soc_exports",
    "control_gaps",
    "recommended_next_steps",
    "limitations",
    "proof_verification",
)


def build_report_data(artifacts: dict[str, object]) -> dict[str, object]:
    """Assemble public-safe report data from latest ADR artifacts."""
    manifest = cast("dict[str, object]", artifacts.get("telemetry-manifest.json", {}) or {})
    sessions = cast("dict[str, object]", artifacts.get("agent-sessions.json", {}) or {})
    detections = cast("dict[str, object]", artifacts.get("detection-results.json", {}) or {})
    graph = cast("dict[str, object]", artifacts.get("correlation-graph.json", {}) or {})
    incidents = cast("dict[str, object]", artifacts.get("adr-incidents.json", {}) or {})
    score = cast("dict[str, object]", artifacts.get("risk-score.json", {}) or {})
    plan = cast("dict[str, object]", artifacts.get("response-plan.json", {}) or {})
    result = cast("dict[str, object]", artifacts.get("response-result.json", {}) or {})
    proof_raw = artifacts.get("adr-proof.json")

    session_list = cast("list[dict[str, object]]", sessions.get("sessions", []) or [])
    high_risk = [
        s.get("public_safe_summary")
        for s in session_list
        if s.get("signals")
    ]
    incident_list = cast("list[dict[str, object]]", incidents.get("incidents", []) or [])
    control_gaps = sorted({
        str(inc.get("incident_category")) for inc in incident_list
        if str(inc.get("severity")) in ("high", "critical")})

    proof_valid = False
    if isinstance(proof_raw, dict):
        proof_valid = verify_proof(proof_from_dict(cast("dict[str, object]", proof_raw)))

    data: dict[str, object] = {
        "schema_version": "1.0",
        "kind": "adr_report",
        "telemetry_sources_present": manifest.get("sources_present", 0),
        "telemetry_sources_total": manifest.get("sources_total", 0),
        "session_count": sessions.get("session_count", 0),
        "high_risk_sessions": high_risk,
        "detection_total": detections.get("detection_total", 0),
        "overall_session_state": detections.get("overall_session_state", "session_clean"),
        "correlation_clusters": graph.get("cluster_count", 0),
        "incident_count": incidents.get("incident_count", 0),
        "incident_categories": sorted({
            str(inc.get("incident_category")) for inc in incident_list}),
        "overall_risk_bucket": score.get("overall_risk_bucket", "unknown"),
        "response_action_count": len(
            cast("list[object]", plan.get("recommended_actions", []) or [])),
        "response_state": result.get("state", "none"),
        "control_gaps": control_gaps,
        "proof_valid": proof_valid,
    }
    return data


def render_markdown(data: dict[str, object]) -> str:
    high_risk = cast("list[object]", data.get("high_risk_sessions", []) or [])
    gaps = cast("list[object]", data.get("control_gaps", []) or [])
    lines = [
        "# CodeTrials Agent Detection & Response report",
        "",
        "## Executive summary",
        "",
        f"- Telemetry sources: {data.get('telemetry_sources_present')}/"
        f"{data.get('telemetry_sources_total')}",
        f"- Agent sessions: {data.get('session_count')}",
        f"- Detections: {data.get('detection_total')} "
        f"(overall {data.get('overall_session_state')})",
        f"- Incidents: {data.get('incident_count')} "
        f"({', '.join(str(c) for c in cast('list[object]', data.get('incident_categories', [])))})",
        f"- Overall risk: {data.get('overall_risk_bucket')}",
        f"- Response: {data.get('response_action_count')} action(s), "
        f"state {data.get('response_state')}",
        f"- Proof verification: {'valid' if data.get('proof_valid') else 'not verified'}",
        "",
        "## High-risk sessions",
        "",
    ]
    if high_risk:
        lines.extend(f"- {session}" for session in high_risk)
    else:
        lines.append("- none")
    lines.extend(["", "## Control gaps", ""])
    if gaps:
        lines.extend(f"- {gap}" for gap in gaps)
    else:
        lines.append("- none")
    lines.extend([
        "",
        "## Recommended next steps",
        "",
        "- Review high-risk sessions and correlated incidents.",
        "- Apply recommended confirm-gated response actions.",
        "- Feed aggregate incident fingerprints into policy and red-team coverage.",
        "",
        "## Limitations",
        "",
        "- Local, fixture-first, deterministic demo data; not real-time production coverage.",
        "- Public-safe artifacts contain categories, buckets, hashes, and reason codes only.",
        "",
    ])
    return "\n".join(lines) + "\n"


def render_html(data: dict[str, object]) -> str:
    high_risk = cast("list[object]", data.get("high_risk_sessions", []) or [])
    gaps = cast("list[object]", data.get("control_gaps", []) or [])
    rows = "".join(
        f"<tr><td>{html.escape(str(k))}</td><td>{html.escape(str(v))}</td></tr>"
        for k, v in data.items() if not isinstance(v, list))
    hr = "".join(f"<li>{html.escape(str(s))}</li>" for s in high_risk) or "<li>none</li>"
    gp = "".join(f"<li>{html.escape(str(g))}</li>" for g in gaps) or "<li>none</li>"
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials Agent Detection &amp; Response report</title></head><body>"
        "<h1>CodeTrials Agent Detection &amp; Response report</h1>"
        f"<table border='1' cellpadding='6'>{rows}</table>"
        f"<h2>High-risk sessions</h2><ul>{hr}</ul>"
        f"<h2>Control gaps</h2><ul>{gp}</ul>"
        "<p><em>Public-safe report generated from local fixture data.</em></p>"
        "</body></html>\n")


def report_is_safe(data: dict[str, object]) -> bool:
    return find_forbidden_keys(data) == []
