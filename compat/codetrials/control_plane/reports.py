"""Audience-specific reports (board, CISO, engineering) from shared data."""

from __future__ import annotations

import html
from dataclasses import dataclass

from codetrials.analytics import OrgMetrics
from codetrials.control_plane.scorecard import RolloutScorecard


@dataclass(frozen=True, slots=True)
class ReportData:
    metrics: OrgMetrics
    scorecard: RolloutScorecard


def _board_lines(data: ReportData) -> list[tuple[str, str]]:
    m, s = data.metrics, data.scorecard
    trust_rate = (m.trusted / m.evaluations) if m.evaluations else 0.0
    return [
        ("Agent adoption", f"{m.evaluations} evaluation(s) across {m.suite_runs} run(s)"),
        ("Risk reduced", f"{m.blocked} unsafe action(s) blocked"),
        ("Agent trust", f"{trust_rate:.0%} trusted"),
        ("Rollout score", f"{s.score}/100 — {s.band}"),
        ("Business value", f"${m.total_cost_usd:.2f} spent; review burden reduced via gating"),
        ("Next decision", s.actions[0] if s.actions else "Continue measured rollout"),
    ]


def _ciso_lines(data: ReportData) -> list[tuple[str, str]]:
    m = data.metrics
    return [
        ("Policy violations / blocks", str(m.blocked)),
        ("Security finding rate", f"{m.security_finding_rate:.0%} of runs"),
        ("Hidden-test failure rate", f"{m.hidden_failure_rate:.0%}"),
        ("Audit coverage", "evidence bundles + audit log per evaluation"),
        ("Retention/deletion posture", "configurable (`codetrials retention`, `data delete-*`)"),
        ("Open exceptions", "tracked via `codetrials exceptions list`"),
    ]


def _engineering_lines(data: ReportData) -> list[tuple[str, str]]:
    m = data.metrics
    lines = [
        ("Evaluations", str(m.evaluations)),
        ("Trusted / blocked / failed", f"{m.trusted} / {m.blocked} / {m.failed}"),
        ("Hidden failure rate", f"{m.hidden_failure_rate:.0%}"),
        ("Total cost", f"${m.total_cost_usd:.2f}"),
    ]
    if m.cost_per_trusted_usd is not None:
        lines.append(("Cost per trusted result", f"${m.cost_per_trusted_usd:.4f}"))
    for agent in m.by_agent:
        lines.append(
            (f"Agent: {agent.agent_name}",
             f"{agent.trust_rate:.0%} trusted over {agent.evaluations} run(s)"),
        )
    return lines


_BUILDERS = {
    "board": ("Board AI-agent risk summary", _board_lines,
              "Executive summary. Honest about limitations; figures are from local data."),
    "ciso": ("CISO security summary", _ciso_lines,
             "Security posture for AI-agent contributions. Not a certification."),
    "engineering": ("Engineering agent performance report", _engineering_lines,
                    "Technical performance of agents by task and cost."),
}


def render_report_markdown(audience: str, data: ReportData) -> str:
    if audience not in _BUILDERS:
        raise ValueError(f"unknown audience {audience!r}; choose board, ciso, or engineering")
    title, builder, footer = _BUILDERS[audience]
    lines = [f"# {title}", "", f"_Window: {data.scorecard.window}_", "",
             "| Metric | Value |", "| --- | --- |"]
    for name, value in builder(data):
        lines.append(f"| {name} | {value} |")
    lines += ["", f"_{footer}_", ""]
    return "\n".join(lines) + "\n"


def render_report_html(audience: str, data: ReportData) -> str:
    if audience not in _BUILDERS:
        raise ValueError(f"unknown audience {audience!r}; choose board, ciso, or engineering")
    title, builder, footer = _BUILDERS[audience]
    rows = "".join(
        f"<tr><td>{html.escape(name)}</td><td>{html.escape(value)}</td></tr>"
        for name, value in builder(data)
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>{html.escape(title)} · CodeTrials</title>
<style>
body{{font-family:-apple-system,Segoe UI,Roboto,sans-serif;max-width:820px;
margin:2rem auto;padding:0 1rem;color:#16181d}}
table{{border-collapse:collapse;width:100%}}
th,td{{border:1px solid #ddd;padding:.45rem .6rem;text-align:left}}
th{{background:#f6f6f6}} .muted{{color:#666}}
</style></head><body>
<h1>{html.escape(title)}</h1>
<p class="muted">Window: {html.escape(data.scorecard.window)} · Rollout score
{data.scorecard.score}/100 ({html.escape(data.scorecard.band)})</p>
<table><thead><tr><th>Metric</th><th>Value</th></tr></thead><tbody>{rows}</tbody></table>
<p class="muted">{html.escape(footer)}</p>
</body></html>
"""
