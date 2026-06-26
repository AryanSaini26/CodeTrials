"""Pilot instrumentation: investor-grade evidence from local data.

Metrics are computed from local evaluation history, runtime sessions, and the
agent inventory. Qualitative fields (feedback, willingness to pay, conversion)
are read from the pilot workspace if present. The investor summary is anonymized:
no repo names, file paths, or source code.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import cast

from codetrials.analytics import compute_org_metrics
from codetrials.db import RunRepository


@dataclass(frozen=True, slots=True)
class PilotMetrics:
    pilot_id: str
    repo_count: int
    agents_evaluated: int
    agent_prs_evaluated: int
    runtime_sessions: int
    actions_intercepted: int
    actions_blocked: int
    approvals_requested: int
    hidden_failures_found: int
    security_findings_found: int
    estimated_review_minutes_saved: int
    customer_feedback: str | None
    willingness_to_pay: str | None
    conversion_status: str | None


def _qualitative(repo_root: Path, pilot_id: str) -> dict[str, str]:
    path = repo_root / ".codetrials" / "pilots" / pilot_id / "metrics.json"
    if not path.is_file():
        return {}
    try:
        raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    except (json.JSONDecodeError, OSError):
        return {}
    return {str(k): str(v) for k, v in raw.items()}


def compute_pilot_metrics(repo_root: Path, pilot_id: str) -> PilotMetrics:
    history = RunRepository(repo_root)
    org = compute_org_metrics(history)

    runtime_sessions = history.list_runtime_sessions(10000)
    actions_intercepted = 0
    actions_blocked = 0
    approvals = 0
    for session in runtime_sessions:
        for entry in history.list_runtime_actions(session.id):
            actions_intercepted += 1
            for decision in entry.decisions:
                if decision.decision == "block":
                    actions_blocked += 1
                elif decision.decision == "require_approval":
                    approvals += 1

    agents = {a.agent_name for a in org.by_agent}
    hidden_failures = round(org.hidden_failure_rate * org.evaluations)
    security_findings = round(org.security_finding_rate * org.evaluations)
    # Conservative estimate: ~20 min of human review saved per evaluated agent PR.
    review_saved = org.evaluations * 20

    qual = _qualitative(repo_root, pilot_id)
    return PilotMetrics(
        pilot_id=pilot_id,
        repo_count=1,
        agents_evaluated=len(agents),
        agent_prs_evaluated=org.evaluations,
        runtime_sessions=len(runtime_sessions),
        actions_intercepted=actions_intercepted,
        actions_blocked=actions_blocked,
        approvals_requested=approvals,
        hidden_failures_found=hidden_failures,
        security_findings_found=security_findings,
        estimated_review_minutes_saved=review_saved,
        customer_feedback=qual.get("customer_feedback"),
        willingness_to_pay=qual.get("willingness_to_pay"),
        conversion_status=qual.get("conversion_status"),
    )


def pilot_metrics_payload(metrics: PilotMetrics) -> dict[str, object]:
    return asdict(metrics)


def pilot_metrics_markdown(metrics: PilotMetrics) -> str:
    m = metrics
    return (
        f"# Pilot metrics — {m.pilot_id}\n\n"
        f"- Repos: {m.repo_count}\n"
        f"- Agents evaluated: {m.agents_evaluated}\n"
        f"- Agent PRs evaluated: {m.agent_prs_evaluated}\n"
        f"- Runtime sessions: {m.runtime_sessions}\n"
        f"- Actions intercepted: {m.actions_intercepted} "
        f"(blocked {m.actions_blocked}, approvals {m.approvals_requested})\n"
        f"- Hidden failures found: {m.hidden_failures_found}\n"
        f"- Security findings found: {m.security_findings_found}\n"
        f"- Estimated review time saved: ~{m.estimated_review_minutes_saved} min\n"
        f"- Feedback: {m.customer_feedback or 'n/a'}\n"
        f"- Willingness to pay: {m.willingness_to_pay or 'n/a'}\n"
        f"- Conversion: {m.conversion_status or 'n/a'}\n"
    )


def investor_summary_markdown(metrics: PilotMetrics) -> str:
    """Anonymized: no repo names, paths, or source — only aggregate evidence."""
    m = metrics
    return (
        "# Pilot investor summary (anonymized)\n\n"
        "_No repository names, file paths, or source code are included._\n\n"
        f"- Agents evaluated: {m.agents_evaluated}\n"
        f"- Agent PRs evaluated: {m.agent_prs_evaluated}\n"
        f"- Runtime actions intercepted: {m.actions_intercepted}\n"
        f"- Unsafe actions blocked: {m.actions_blocked}\n"
        f"- Approvals requested: {m.approvals_requested}\n"
        f"- Hidden failures found: {m.hidden_failures_found}\n"
        f"- Security findings found: {m.security_findings_found}\n"
        f"- Estimated review time saved: ~{m.estimated_review_minutes_saved} min\n"
        f"- Conversion status: {m.conversion_status or 'in progress'}\n\n"
        "Figures are from local evaluation data; zeros are reported honestly.\n"
    )
