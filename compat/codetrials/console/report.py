"""Console report (Phase 12).

Renders one console report (HTML or Markdown) from the unified console state. Public-safe:
categories, buckets, hashes, and reason codes only.
"""

from __future__ import annotations

import html
from typing import cast

REPORT_SECTIONS: tuple[str, ...] = (
    "executive_summary",
    "setup_status",
    "session_summary",
    "incident_summary",
    "trust_summary",
    "evidence_summary",
    "recommended_next_actions",
    "limitations",
    "proof_verification",
)

_LIMITATIONS: tuple[str, ...] = (
    "Local demo / fixture data only; not production, customer, or real telemetry.",
    "The console summarizes existing artifacts; it does not detect, score, or enforce.",
    "Source-free: no source code, prompts, diffs, logs, secrets, paths, or repo names.",
)


def build_health(state: dict[str, object]) -> dict[str, object]:
    """Build a compact console health summary from a console state."""
    setup = cast("dict[str, object]", state.get("setup", {}))
    proofs = cast("dict[str, object]", state.get("proofs", {}))
    sessions = cast("list[object]", state.get("sessions", []))
    incidents = cast("list[object]", state.get("incidents", []))
    return {
        "mode": str(state.get("mode", "local")),
        "setup_status": str(setup.get("overall_status", "console_setup_incomplete")),
        "setup_missing_count": setup.get("missing_count", 0),
        "session_count": len(sessions),
        "incident_count": len(incidents),
        "proofs_state": str(proofs.get("state", "console_evidence_incomplete")),
        "proofs_valid_count": proofs.get("valid_count", 0),
        "proofs_invalid_count": proofs.get("invalid_count", 0),
        "recommended_action_count": len(
            cast("list[object]", state.get("recommended_next_actions", []))),
        "state": "console_ready",
    }


def render_markdown(state: dict[str, object]) -> str:
    setup = cast("dict[str, object]", state.get("setup", {}))
    trust = cast("dict[str, object]", state.get("trust", {}))
    proofs = cast("dict[str, object]", state.get("proofs", {}))
    sessions = cast("list[dict[str, object]]", state.get("sessions", []))
    incidents = cast("list[dict[str, object]]", state.get("incidents", []))
    actions = cast("list[dict[str, object]]", state.get("recommended_next_actions", []))
    lines = [
        "# CodeTrials console report",
        "",
        "One console summarizing setup, sessions, incidents, trust, and evidence from existing "
        "CodeTrials artifacts.",
        "",
        "## Setup status",
        f"- overall: {setup.get('overall_status', 'unknown')}",
        f"- missing components: {setup.get('missing_count', 0)}",
        "",
        "## Sessions",
        f"- count: {len(sessions)}",
        f"- highest risk: {sessions[0]['risk_bucket'] if sessions else 'none'}",
        "",
        "## Incidents",
        f"- count: {len(incidents)}",
        f"- highest severity: {incidents[0]['severity_bucket'] if incidents else 'none'}",
        "",
        "## Trust",
        f"- score bucket: {trust.get('trust_score_bucket', 'unknown')}",
        f"- gaps: {trust.get('gap_count', 0)} (critical: {trust.get('critical_gap_count', 0)})",
        "",
        "## Evidence / proofs",
        f"- state: {proofs.get('state', 'unknown')}",
        f"- valid: {proofs.get('valid_count', 0)}, invalid: {proofs.get('invalid_count', 0)}",
        "",
        "## Recommended next actions",
    ]
    for action in actions:
        lines.append(
            f"- [{action.get('severity_bucket')}] {action.get('action_category')}: "
            f"{action.get('public_safe_summary')}")
    lines.extend(["", "## Limitations"])
    lines.extend(f"- {item}" for item in _LIMITATIONS)
    lines.append("")
    return "\n".join(lines) + "\n"


def render_html(state: dict[str, object]) -> str:
    setup = cast("dict[str, object]", state.get("setup", {}))
    trust = cast("dict[str, object]", state.get("trust", {}))
    proofs = cast("dict[str, object]", state.get("proofs", {}))
    sessions = cast("list[dict[str, object]]", state.get("sessions", []))
    incidents = cast("list[dict[str, object]]", state.get("incidents", []))
    actions = cast("list[dict[str, object]]", state.get("recommended_next_actions", []))
    action_rows = "".join(
        f"<li>[{html.escape(str(a.get('severity_bucket')))}] "
        f"{html.escape(str(a.get('action_category')))}: "
        f"{html.escape(str(a.get('public_safe_summary')))}</li>"
        for a in actions)
    limitations = "".join(f"<li>{html.escape(item)}</li>" for item in _LIMITATIONS)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials console report</title></head><body>"
        "<h1>CodeTrials console report</h1>"
        "<p>One console summarizing setup, sessions, incidents, trust, and evidence from existing "
        "CodeTrials artifacts.</p>"
        f"<h2>Setup</h2><p>{html.escape(str(setup.get('overall_status', 'unknown')))} "
        f"({setup.get('missing_count', 0)} missing)</p>"
        f"<h2>Sessions</h2><p>{len(sessions)} session(s); highest risk "
        f"{html.escape(str(sessions[0]['risk_bucket'])) if sessions else 'none'}</p>"
        f"<h2>Incidents</h2><p>{len(incidents)} incident(s); highest severity "
        f"{html.escape(str(incidents[0]['severity_bucket'])) if incidents else 'none'}</p>"
        f"<h2>Trust</h2><p>score {html.escape(str(trust.get('trust_score_bucket', 'unknown')))}; "
        f"{trust.get('gap_count', 0)} gap(s)</p>"
        f"<h2>Evidence / proofs</h2><p>{html.escape(str(proofs.get('state', 'unknown')))} "
        f"(valid {proofs.get('valid_count', 0)}, invalid {proofs.get('invalid_count', 0)})</p>"
        f"<h2>Recommended next actions</h2><ul>{action_rows}</ul>"
        f"<h2>Limitations</h2><ul>{limitations}</ul>"
        "<p><em>Source-free, local demo. Categories, buckets, hashes, and reason codes only.</em>"
        "</p></body></html>\n"
    )
