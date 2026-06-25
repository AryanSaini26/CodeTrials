"""A recurring monthly trust/risk report to drive retention."""

from __future__ import annotations

from datetime import UTC, datetime

from codetrials.analytics import compute_org_metrics
from codetrials.db import RunRepository
from codetrials.retention.alerts import AlertConfig, evaluate_alerts, load_alert_config


def build_monthly_report(history: RunRepository, repo_root: object | None = None) -> str:
    """Render a monthly summary of adoption, risk, and any triggered alerts."""
    from pathlib import Path

    metrics = compute_org_metrics(history)
    config = (
        load_alert_config(repo_root)
        if isinstance(repo_root, Path)
        else AlertConfig()
    )
    alerts = evaluate_alerts(metrics, config)
    month = datetime.now(UTC).strftime("%B %Y")
    lines = [
        f"# CodeTrials monthly report — {month}",
        "",
        f"- Evaluations: {metrics.evaluations} across {metrics.suite_runs} suite run(s)",
        f"- Trusted: {metrics.trusted} · Blocked: {metrics.blocked}",
        f"- Policy block rate: {metrics.policy_block_rate:.0%}",
        f"- Security finding rate: {metrics.security_finding_rate:.0%}",
    ]
    if metrics.cost_per_trusted_usd is not None:
        lines.append(f"- Cost per trusted result: ${metrics.cost_per_trusted_usd:.4f}")
    lines += ["", "## Agents", ""]
    for agent in metrics.by_agent:
        lines.append(
            f"- {agent.agent_name}: {agent.trust_rate:.0%} trusted "
            f"({agent.trusted}/{agent.evaluations})"
        )
    lines += ["", "## Alerts", ""]
    if alerts:
        lines.extend(f"- ⚠ {alert.message}" for alert in alerts)
    else:
        lines.append("- No alerts triggered.")
    lines += [
        "",
        "## Recommendation",
        "",
        "Re-run your benchmark to catch agent drift and new model versions.",
    ]
    return "\n".join(lines)
