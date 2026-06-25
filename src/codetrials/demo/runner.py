"""Run self-contained product demos and render a polished report."""

from __future__ import annotations

import html
import shutil
from dataclasses import dataclass
from pathlib import Path

from codetrials.demo.scenarios import DemoScenario, get_scenario
from codetrials.ingest.slack import SlackThread, scan_thread
from codetrials.pr.gate import PRGateReport, analyze_pr


@dataclass(frozen=True, slots=True)
class DemoResult:
    scenario: str
    title: str
    verdict: str
    summary: str
    report_path: Path


def demos_root(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "demos"


def reset_demos(repo_root: Path) -> int:
    """Remove all demo output; returns the number of scenarios cleared."""
    root = demos_root(repo_root)
    if not root.is_dir():
        return 0
    count = sum(1 for child in root.iterdir() if child.is_dir())
    shutil.rmtree(root)
    return count


def latest_report(repo_root: Path) -> Path | None:
    root = demos_root(repo_root)
    if not root.is_dir():
        return None
    reports = sorted(root.glob("*/report.html"), key=lambda p: p.stat().st_mtime)
    return reports[-1] if reports else None


def run_scenario(repo_root: Path, name: str) -> DemoResult:
    """Run a demo scenario and write its HTML report."""
    scenario = get_scenario(name)
    directory = demos_root(repo_root) / name
    directory.mkdir(parents=True, exist_ok=True)
    if scenario.kind == "slack":
        result = _run_slack(scenario, directory)
    elif scenario.kind == "compare":
        result = _run_compare(scenario, directory)
    elif scenario.kind == "static":
        result = _run_static(scenario, directory)
    else:
        result = _run_diff(scenario, directory)
    return result


def _run_static(scenario: DemoScenario, directory: Path) -> DemoResult:
    body = f"<p>{html.escape(scenario.story)}</p>{scenario.body}"
    path = _write(directory, scenario, body)
    return DemoResult(scenario.name, scenario.title, "pass", "narrative demo", path)


def _run_diff(scenario: DemoScenario, directory: Path) -> DemoResult:
    report = analyze_pr(scenario.diff)
    summary = (
        f"{len(report.changed_files)} file(s) changed · {len(report.findings)} finding(s) · "
        f"verdict {report.verdict}"
    )
    body = _diff_section(scenario, report)
    path = _write(directory, scenario, body)
    return DemoResult(scenario.name, scenario.title, report.verdict, summary, path)


def _run_compare(scenario: DemoScenario, directory: Path) -> DemoResult:
    first = analyze_pr(scenario.diff)
    second = analyze_pr(scenario.second_diff)
    safer = scenario.agent if first.verdict != "block" else scenario.second_agent
    summary = (
        f"{scenario.agent}: {first.verdict} · {scenario.second_agent}: {second.verdict}"
    )
    body = (
        f"<h2>{html.escape(scenario.agent)}</h2>{_diff_section(scenario, first)}"
        f"<h2>{html.escape(scenario.second_agent)}</h2>{_gate_table(second)}"
        f"<p><strong>Recommendation:</strong> prefer "
        f"<code>{html.escape(safer)}</code> for this task.</p>"
    )
    verdict = "block" if "block" in (first.verdict, second.verdict) else first.verdict
    path = _write(directory, scenario, body)
    return DemoResult(scenario.name, scenario.title, verdict, summary, path)


def _run_slack(scenario: DemoScenario, directory: Path) -> DemoResult:
    from codetrials.demo.scenarios import SLACK_MESSAGES
    from codetrials.ingest.slack import SlackMessage

    thread = SlackThread(
        channel="engineering",
        thread_ts="1.1",
        messages=tuple(
            SlackMessage(user=user, text=text) for user, text in SLACK_MESSAGES
        ),
    )
    hits = scan_thread(thread)
    rows = "".join(
        f"<tr><td>{html.escape(hit.category)}</td><td>{hit.message_index}</td>"
        f"<td>{html.escape(hit.evidence)}</td></tr>"
        for hit in hits
    )
    body = (
        f"<p>{html.escape(scenario.story)}</p>"
        "<table><thead><tr><th>Risk</th><th>Msg #</th><th>Evidence</th></tr></thead>"
        f"<tbody>{rows}</tbody></table>"
    )
    path = _write(directory, scenario, body)
    summary = f"{len(hits)} team-agent context risk(s) detected"
    verdict = "block" if hits else "pass"
    return DemoResult(scenario.name, scenario.title, verdict, summary, path)


def _diff_section(scenario: DemoScenario, report: PRGateReport) -> str:
    return f"<p>{html.escape(scenario.story)}</p>" + _gate_table(report)


def _gate_table(report: PRGateReport) -> str:
    badge = {
        "pass": "✅ pass",
        "warn": "⚠️ warnings",
        "block": "🛑 blocked",
    }.get(report.verdict, report.verdict)
    findings = "".join(
        f"<tr><td>{html.escape(f.severity)}</td><td>{html.escape(f.category)}</td>"
        f"<td><code>{html.escape(f.file)}</code></td></tr>"
        for f in report.findings
    )
    packs = ", ".join(report.route.recommended_packs) or "—"
    table = (
        f"<p><strong>Verdict:</strong> {badge} · recommended packs: {html.escape(packs)}</p>"
    )
    if findings:
        table += (
            "<table><thead><tr><th>Severity</th><th>Category</th><th>File</th></tr></thead>"
            f"<tbody>{findings}</tbody></table>"
        )
    return table


def _write(directory: Path, scenario: DemoScenario, body: str) -> Path:
    document = (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        f"<title>CodeTrials demo — {html.escape(scenario.title)}</title>"
        "<style>body{font:16px system-ui;max-width:820px;margin:auto;padding:2rem}"
        "table{width:100%;border-collapse:collapse}td,th{padding:.5rem;"
        "border-bottom:1px solid #ddd;text-align:left}code{overflow-wrap:anywhere}</style>"
        "</head><body>"
        f"<h1>{html.escape(scenario.title)}</h1>{body}"
        "<hr><p><em>CodeTrials demo — independent verification of AI coding agents. "
        "No API keys, no data left your machine.</em></p></body></html>"
    )
    path = directory / "report.html"
    path.write_text(document, encoding="utf-8")
    return path
