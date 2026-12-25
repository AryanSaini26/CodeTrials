"""Render a polished, buyer-ready pilot report grounded in local results."""

from __future__ import annotations

import html
from dataclasses import dataclass

from codetrials.analytics import OrgMetrics
from codetrials.pilot.workspace import PilotRecord


@dataclass(frozen=True, slots=True)
class PilotReport:
    record: PilotRecord
    metrics: OrgMetrics | None
    recommendations: tuple[str, ...]


def _recommendations(metrics: OrgMetrics | None) -> tuple[str, ...]:
    if metrics is None or metrics.evaluations == 0:
        return (
            "Run at least one evaluation to ground this report in real results.",
            "Start agents in warn mode, then tighten the policy from findings.",
        )
    recs: list[str] = []
    safest = max(metrics.by_agent, key=lambda a: a.trust_rate, default=None)
    if safest is not None and safest.evaluations:
        recs.append(
            f"Safest agent observed: {safest.agent_name} "
            f"({safest.trust_rate:.0%} trusted over {safest.evaluations} runs)."
        )
    if metrics.policy_block_rate > 0.25:
        recs.append(
            f"Block rate is high ({metrics.policy_block_rate:.0%}); require approval "
            "on risky task types before broad rollout."
        )
    else:
        recs.append(
            f"Block rate is moderate ({metrics.policy_block_rate:.0%}); a guarded "
            "rollout with hidden checks is reasonable."
        )
    if metrics.security_finding_rate > 0:
        recs.append(
            f"Security findings appear in {metrics.security_finding_rate:.0%} of runs; "
            "keep the security packs on in CI."
        )
    return tuple(recs)


def build_pilot_report(record: PilotRecord, metrics: OrgMetrics | None) -> PilotReport:
    return PilotReport(
        record=record,
        metrics=metrics,
        recommendations=_recommendations(metrics),
    )


def render_pilot_markdown(report: PilotReport) -> str:
    r = report.record
    lines = [
        f"# CodeTrials pilot report: {r.company}",
        "",
        f"- Pilot: {r.pilot_id}",
        f"- State: {r.state}",
        "",
        "## Can this agent safely modify our codebase?",
        "",
    ]
    m = report.metrics
    if m is not None and m.evaluations:
        lines += [
            f"- Evaluations: {m.evaluations}",
            f"- Trusted: {m.trusted}  ·  Blocked: {m.blocked}  ·  Failed: {m.failed}",
            f"- Policy block rate: {m.policy_block_rate:.0%}",
            f"- Security finding rate: {m.security_finding_rate:.0%}",
            "",
            "### By agent",
            "",
            "| Agent | Evaluations | Trusted | Blocked | Trust rate |",
            "| --- | --- | --- | --- | --- |",
        ]
        for a in m.by_agent:
            lines.append(
                f"| {a.agent_name} | {a.evaluations} | {a.trusted} | {a.blocked} "
                f"| {a.trust_rate:.0%} |"
            )
        lines.append("")
    else:
        lines += ["No evaluations recorded yet for this pilot.", ""]
    lines += ["## Recommendations", ""]
    lines += [f"- {rec}" for rec in report.recommendations]
    lines += [
        "",
        "## Privacy",
        "",
        "Source code, raw diffs, and logs never left the pilot environment by "
        "default. Only this redacted summary is shared.",
        "",
    ]
    return "\n".join(lines) + "\n"


def render_pilot_html(report: PilotReport) -> str:
    r = report.record
    m = report.metrics
    rows = ""
    if m is not None and m.evaluations:
        for a in m.by_agent:
            rows += (
                f"<tr><td>{html.escape(a.agent_name)}</td><td>{a.evaluations}</td>"
                f"<td>{a.trusted}</td><td>{a.blocked}</td>"
                f"<td>{a.trust_rate:.0%}</td></tr>"
            )
        summary = (
            f"<p>Evaluations: <b>{m.evaluations}</b> · Trusted: <b>{m.trusted}</b> · "
            f"Blocked: <b>{m.blocked}</b> · Block rate: <b>{m.policy_block_rate:.0%}</b> · "
            f"Security finding rate: <b>{m.security_finding_rate:.0%}</b></p>"
        )
        table = (
            "<table><thead><tr><th>Agent</th><th>Evaluations</th><th>Trusted</th>"
            f"<th>Blocked</th><th>Trust rate</th></tr></thead><tbody>{rows}</tbody></table>"
        )
    else:
        summary = "<p>No evaluations recorded yet for this pilot.</p>"
        table = ""
    recs = "".join(f"<li>{html.escape(rec)}</li>" for rec in report.recommendations)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>CodeTrials pilot report: {html.escape(r.company)}</title>
<style>
body{{font-family:-apple-system,Segoe UI,Roboto,sans-serif;max-width:880px;
margin:2rem auto;padding:0 1rem;color:#1a1a1a}}
h1{{font-size:1.6rem}} table{{border-collapse:collapse;width:100%}}
th,td{{border:1px solid #ddd;padding:.45rem .6rem;text-align:left}}
th{{background:#f6f6f6}} .muted{{color:#666}}
</style></head><body>
<h1>CodeTrials pilot report: {html.escape(r.company)}</h1>
<p class="muted">Pilot {html.escape(r.pilot_id)} · state {html.escape(r.state)}</p>
<h2>Can this agent safely modify our codebase?</h2>
{summary}
{table}
<h2>Recommendations</h2>
<ul>{recs}</ul>
<h2>Privacy</h2>
<p class="muted">Source code, raw diffs, and logs never left the pilot
environment by default. Only this redacted summary is shared.</p>
</body></html>
"""
