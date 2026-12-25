"""ADR GitHub-native artifacts (Phase 30).

Renders PR comments, issue comments, and check-run JSON from an ADR alert/incidents summary.
Pass/warn/fail/critical states are represented. Public-safe: categories, buckets, and reason codes
only — never raw PR/issue text, paths, names, or emails.
"""

from __future__ import annotations

from typing import cast

COMMENT_MARKER = "<!-- codetrials-adr -->"

# Overall risk bucket -> (check conclusion, state label).
_STATE: dict[str, tuple[str, str]] = {
    "critical": ("failure", "critical"),
    "high": ("failure", "fail"),
    "medium": ("neutral", "warn"),
    "low": ("success", "pass"),
    "unknown": ("neutral", "pass"),
}


def _summary(alert: dict[str, object]) -> tuple[str, str, list[dict[str, object]]]:
    risk = str(alert.get("overall_risk_bucket", "unknown"))
    conclusion, state = _STATE.get(risk, ("neutral", "pass"))
    incidents = cast("list[dict[str, object]]", alert.get("incidents", []) or [])
    return conclusion, state, incidents


def render_pr_comment(alert: dict[str, object]) -> str:
    _, state, incidents = _summary(alert)
    lines = [
        COMMENT_MARKER,
        "## CodeTrials Agent Detection & Response",
        "",
        f"**Status:** {state.upper()} · overall risk {alert.get('overall_risk_bucket')} · "
        f"{len(incidents)} incident(s)",
        "",
    ]
    if incidents:
        lines.append("| Incident | Category | Severity | Confidence |")
        lines.append("| --- | --- | --- | --- |")
        for inc in incidents:
            lines.append(
                f"| {inc.get('friendly_id')} | {inc.get('incident_category')} | "
                f"{inc.get('severity')} | {inc.get('confidence')} |")
    else:
        lines.append("No risky agent sessions detected.")
    lines.extend(("", "_Public-safe summary. Fixture/local mode._"))
    return "\n".join(lines) + "\n"


def render_issue_comment(alert: dict[str, object]) -> str:
    _, state, incidents = _summary(alert)
    return (
        f"{COMMENT_MARKER}\n"
        f"CodeTrials ADR: **{state.upper()}** — {len(incidents)} incident(s), "
        f"overall risk {alert.get('overall_risk_bucket')}.\n")


def render_check_run(alert: dict[str, object]) -> dict[str, object]:
    conclusion, state, incidents = _summary(alert)
    return {
        "name": "CodeTrials ADR",
        "status": "completed",
        "conclusion": conclusion,
        "state": state,
        "output": {
            "title": f"ADR: {state} ({len(incidents)} incident(s))",
            "summary": (
                f"Overall risk {alert.get('overall_risk_bucket')}; "
                f"{len(incidents)} correlated incident(s). Public-safe."),
            "incident_categories": sorted({
                str(inc.get("incident_category")) for inc in incidents}),
        },
    }
