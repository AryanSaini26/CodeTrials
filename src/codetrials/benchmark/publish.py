"""Publish a benchmark campaign as a public static site."""

from __future__ import annotations

import html
import json
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.benchmark.campaign import render_campaign_markdown
from codetrials.benchmark.persistence import exclusive_update, replace_text


@dataclass(frozen=True, slots=True)
class PublishedSite:
    directory: str
    files: tuple[str, ...]


def render_campaign_html(report: dict[str, object]) -> str:
    """Render a campaign report as a standalone HTML page."""
    name = html.escape(str(report.get("campaign", "benchmark")))
    rows = ""
    agents = report.get("agents", [])
    if isinstance(agents, list):
        for entry in cast("list[object]", agents):
            if not isinstance(entry, dict):
                continue
            agent = cast("dict[str, object]", entry)
            trust = agent.get("trust_score")
            trust_str = "-" if trust is None else str(trust)
            pass_rate = cast("float", agent.get("pass_rate", 0.0))
            rows += (
                f"<tr><td>{html.escape(str(agent.get('agent_name')))}</td>"
                f"<td>{agent.get('attempts')}</td><td>{pass_rate:.0%}</td>"
                f"<td>{trust_str}</td></tr>"
            )
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        f"<title>The 2026 AI Coding Agent Trust Report - {name}</title>"
        "<style>body{font:16px system-ui;max-width:860px;margin:auto;padding:2rem}"
        "table{width:100%;border-collapse:collapse}td,th{padding:.5rem;"
        "border-bottom:1px solid #ddd;text-align:left}</style></head><body>"
        f"<h1>AI Coding Agent Trust Report - {name}</h1>"
        "<p>Independent evaluation of AI coding agents on real repository tasks. "
        "No private source code is included in this report.</p>"
        "<h2>Leaderboard</h2>"
        "<table><thead><tr><th>Agent</th><th>Attempts</th><th>Pass rate</th>"
        f"<th>Trust</th></tr></thead><tbody>{rows}</tbody></table>"
        "<h2>Limitations</h2><ul>"
        "<li>Results reflect the chosen tasks and configurations, not all use cases.</li>"
        "<li>Hidden checks reduce but do not eliminate overfitting risk.</li>"
        "<li>Scores are advisory inputs, not guarantees.</li></ul>"
        "<p><a href='data.json'>Machine-readable data</a> · "
        "<strong>Run this benchmark on your repo</strong> with CodeTrials.</p>"
        "</body></html>"
    )


def publish_site(report: dict[str, object], out_dir: Path) -> PublishedSite:
    """Write index.html, data.json, and report.md into a static site directory."""
    # Render all formats before touching any previously published file.
    html = render_campaign_html(report)
    data = json.dumps(report, indent=2)
    markdown = render_campaign_markdown(report)
    with exclusive_update(out_dir.parent / f".{out_dir.name}.publish.json"):
        replace_text(out_dir / "data.json", data)
        replace_text(out_dir / "report.md", markdown)
        replace_text(out_dir / "index.html", html)
    return PublishedSite(
        directory=str(out_dir), files=("index.html", "data.json", "report.md")
    )
