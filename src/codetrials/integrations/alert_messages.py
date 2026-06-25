"""Operational agent-risk alert events and their redacted message rendering."""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.db import RunRepository
from codetrials.risk import scan_and_redact

ALERT_TYPES = frozenset(
    {
        "policy_blocked",
        "approval_required",
        "hidden_test_failed",
        "security_finding_high",
        "agent_trust_dropped",
        "new_agent_version_detected",
        "monthly_report_ready",
    }
)


@dataclass(frozen=True, slots=True)
class AlertEvent:
    alert_type: str
    project: str
    agent: str
    pr_url: str | None
    decision: str
    top_finding: str | None
    report_link: str | None
    recommended_action: str


def build_alert_text(event: AlertEvent) -> str:
    lines = [
        f"CodeTrials alert: {event.alert_type}",
        f"Project: {event.project}",
        f"Agent: {event.agent}",
    ]
    if event.pr_url:
        lines.append(f"PR: {event.pr_url}")
    lines.append(f"Decision: {event.decision}")
    if event.top_finding:
        lines.append(f"Top finding: {event.top_finding}")
    if event.report_link:
        lines.append(f"Report: {event.report_link}")
    lines.append(f"Recommended: {event.recommended_action}")
    # Redaction guarantees no source/diff/secret leaks into the message.
    return scan_and_redact("\n".join(lines), "alert.txt").text


_RECOMMENDED = {
    "policy_blocked": "Review the blocked change before merging.",
    "approval_required": "Request human approval for this change.",
    "hidden_test_failed": "Do not trust this agent for this task type yet.",
    "security_finding_high": "Escalate to security; keep the security packs on.",
    "agent_trust_dropped": "Tighten the rollout policy for this agent.",
    "new_agent_version_detected": "Re-run the benchmark for the new version.",
    "monthly_report_ready": "Share the monthly trust report with stakeholders.",
}


def latest_alert_event(history: RunRepository, project: str = "local") -> AlertEvent | None:
    """Construct an alert event from the most recent suite run, if any."""
    suite = history.get_latest_suite_run()
    if suite is None:
        return None
    runs = history.list_agent_runs(suite.id)
    blocked = next((r for r in runs if r.status == "blocked"), None)
    target = blocked or (runs[0] if runs else None)
    if target is None:
        return None
    findings = history.list_findings(target.id)
    top = findings[0].category if findings else None
    alert_type = "policy_blocked" if blocked is not None else "monthly_report_ready"
    decision = "blocked" if blocked is not None else target.status
    return AlertEvent(
        alert_type=alert_type,
        project=project,
        agent=target.agent_name,
        pr_url=None,
        decision=decision,
        top_finding=top,
        report_link=suite.report_html_path,
        recommended_action=_RECOMMENDED.get(alert_type, "Review the latest report."),
    )


def sample_alert_event() -> AlertEvent:
    return AlertEvent(
        alert_type="policy_blocked",
        project="demo-project",
        agent="demo-agent",
        pr_url="https://example.test/pr/1",
        decision="blocked",
        top_finding="secret_detected",
        report_link="runs/report.html",
        recommended_action=_RECOMMENDED["policy_blocked"],
    )
