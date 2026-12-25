"""Generate a polished private benchmark report for a partner engagement."""

from __future__ import annotations

import html

from codetrials.agents import route_agents
from codetrials.benchmark import BenchmarkReportData, build_benchmark_report
from codetrials.db import RunRepository

_SECTIONS = (
    "Executive summary",
    "Agents tested",
    "Repository and task methodology",
    "Hidden and public validation",
    "Security findings",
    "Trust score by task type",
    "Cost and time analysis",
    "Policy recommendations",
    "Where agents should be allowed",
    "Where agents require review",
    "Where agents should be blocked",
    "Next 30-day rollout plan",
)


def build_partner_report_html(
    history: RunRepository, suite_run_id: str, partner_name: str
) -> str:
    """Render a self-contained HTML private benchmark report."""
    data = build_benchmark_report(history, suite_run_id)
    body = "".join(
        [
            _executive(data, partner_name),
            _leaderboard(data),
            _routing(history, suite_run_id),
            _narrative(data),
        ]
    )
    return _document(f"{partner_name} — AI Agent Reliability Report", body)


def _executive(data: BenchmarkReportData, partner: str) -> str:
    rec = data.recommended_agent or "—"
    return (
        f"<h1>{html.escape(partner)} — AI Agent Reliability Report</h1>"
        "<p>Prepared by CodeTrials — independent verification of AI coding agents.</p>"
        "<h2>1. Executive summary</h2>"
        f"<p>Across <strong>{data.total_runs}</strong> evaluated attempts, the most "
        f"trustworthy agent on this work was <strong>{html.escape(rec)}</strong>. "
        f"Average score {data.average_score:.1f}; {data.flaky_pairs} flaky agent/task "
        "pair(s) were observed.</p>"
    )


def _leaderboard(data: BenchmarkReportData) -> str:
    rows = ""
    for row in data.agents:
        trust = "—" if row.trust_score is None else f"{row.trust_score:.0f}"
        cpp = "—" if row.cost_per_pass_usd is None else f"${row.cost_per_pass_usd:.4f}"
        rows += (
            f"<tr><td>{row.rank}</td><td>{html.escape(row.agent_name)}</td>"
            f"<td>{row.pass_rate:.0%}</td><td>{row.mean_score:.1f}</td>"
            f"<td>{trust}</td><td>{cpp}</td><td>{html.escape(row.verdict)}</td></tr>"
        )
    return (
        "<h2>2. Agents tested</h2>"
        "<table><thead><tr><th>Rank</th><th>Agent</th><th>Pass rate</th>"
        "<th>Mean</th><th>Trust</th><th>Cost/pass</th><th>Verdict</th></tr></thead>"
        f"<tbody>{rows}</tbody></table>"
    )


def _routing(history: RunRepository, suite_run_id: str) -> str:
    try:
        recommendations = route_agents(history, suite_run_id)
    except ValueError:
        return (
            "<h2>Agent routing recommendations</h2>"
            "<p>Routing recommendations need completed trust profiles.</p>"
        )
    rows = ""
    for item in recommendations:
        rows += (
            f"<tr><td>{html.escape(item.task_tag)}</td>"
            f"<td>{html.escape(item.agent_name)}</td>"
            f"<td>{html.escape(item.verdict)}</td>"
            f"<td>{item.score:.2f}</td>"
            f"<td>{html.escape(item.reason)}</td></tr>"
        )
    return (
        "<h2>Agent routing recommendations</h2>"
        "<table><thead><tr><th>Task type</th><th>Agent</th><th>Verdict</th>"
        "<th>Route score</th><th>Reason</th></tr></thead>"
        f"<tbody>{rows}</tbody></table>"
    )


def _narrative(data: BenchmarkReportData) -> str:
    blocked = [r.agent_name for r in data.agents if r.verdict == "blocked"]
    trusted = [r.agent_name for r in data.agents if r.verdict == "trusted"]
    review = [r.agent_name for r in data.agents if r.verdict not in ("trusted", "blocked")]
    parts: list[str] = []
    for index, section in enumerate(_SECTIONS[2:], start=3):
        parts.append(f"<h2>{index}. {section}</h2>")
        if section == "Where agents should be allowed":
            parts.append(f"<p>{_join(trusted) or 'None yet — gather more attempts.'}</p>")
        elif section == "Where agents require review":
            parts.append(f"<p>{_join(review) or 'None.'}</p>")
        elif section == "Where agents should be blocked":
            parts.append(f"<p>{_join(blocked) or 'None.'}</p>")
        else:
            parts.append(
                "<p>See methodology and the leaderboard above; this section is "
                "tailored during delivery.</p>"
            )
    return "".join(parts)


def _join(names: list[str]) -> str:
    return ", ".join(html.escape(name) for name in names)


def _document(title: str, body: str) -> str:
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        f"<title>{html.escape(title)}</title>"
        "<style>body{font:16px system-ui;max-width:900px;margin:auto;padding:2rem;color:#1a1a1a}"
        "h1{font-size:1.8rem}h2{margin-top:2rem;border-bottom:2px solid #eee;padding-bottom:.3rem}"
        "table{width:100%;border-collapse:collapse}"
        "td,th{padding:.5rem;border-bottom:1px solid #ddd;text-align:left}</style></head><body>"
        f"{body}"
        "<hr><p><em>Independent report generated by CodeTrials. Advisory; review before "
        "acting.</em></p></body></html>"
    )
