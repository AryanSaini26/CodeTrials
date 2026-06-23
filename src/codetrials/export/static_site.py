"""Containment-safe, sanitized static-site export for one suite run."""

from __future__ import annotations

import html
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from codetrials.analysis import (
    AgentComparison,
    ReliabilityProfile,
    TagRecommendation,
    TrustProfile,
    analyze_reliability,
    analyze_trust,
    compare_suite,
)
from codetrials.db import RunRepository
from codetrials.db.models import AgentRunRecord
from codetrials.risk import scan_and_redact
from codetrials.trace import TraceParseError, build_timeline, format_elapsed, parse_trace

_RUN_FILES = (
    "report.html",
    "report.json",
    "manifest.json",
    "diff.patch",
    "diff-summary.json",
    "verify/results.json",
    "findings.json",
    "score.json",
    "metadata.json",
)
_COMMAND_FILE = re.compile(
    r"^\d{3}_[A-Za-z0-9-]+\.(?:stdout\.log|stderr\.log|json)$"
)


@dataclass(frozen=True, slots=True)
class StaticExportResult:
    destination: Path
    files: tuple[str, ...]


def export_static_site(
    history: RunRepository, suite_run_id: str, destination: Path
) -> StaticExportResult:
    suite = history.get_suite_run(suite_run_id)
    if suite is None:
        raise ValueError(f"unknown suite run: {suite_run_id}")
    managed_path = history.repo_root / ".codetrials" / "runs"
    _reject_symlink_components(managed_path, history.repo_root)
    managed_runs = managed_path.resolve()
    suite_path = Path(suite.artifact_directory)
    if suite_path.is_symlink():
        raise ValueError("suite artifact root must not be a symlink")
    _reject_symlink_components(suite_path.absolute(), history.repo_root)
    suite_root = suite_path.resolve()
    if not suite_root.is_dir() or not suite_root.is_relative_to(managed_runs):
        raise ValueError("suite artifacts are outside the managed runs directory")
    target = destination.resolve()
    if target.is_relative_to(suite_root):
        raise ValueError("static export destination must be outside suite artifacts")
    if destination.is_symlink() or (destination.exists() and not destination.is_dir()):
        raise ValueError("static export destination must be a real directory")
    if destination.exists() and any(destination.iterdir()):
        raise ValueError(f"static export destination is not empty: {destination}")

    runs = history.list_agent_runs(suite.id)
    run_roots = {run.run_id: _validated_run_root(run, suite_root) for run in runs}
    copy_plan = _copy_plan(suite_root, runs, run_roots)
    comparison = compare_suite(history, suite.id)
    reliability = analyze_reliability(history, suite.id)
    trust = analyze_trust(history, suite.id)

    target.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    for source, relative in copy_plan:
        _write_sanitized(target / relative, source.read_text(encoding="utf-8", errors="replace"))
        written.append(relative.as_posix())

    generated = {
        Path("index.html"): _index_html(suite.suite_name, suite.id, runs),
        Path("comparison.html"): _comparison_html(comparison.agents),
        Path("reliability.html"): _reliability_html(reliability.profiles),
        Path("trust.html"): _trust_html(trust.profiles, trust.recommendations),
    }
    copied_by_run = _copied_paths_by_run(copy_plan, runs)
    for run in runs:
        generated[Path("agent-runs") / run.run_id / "timeline.html"] = _timeline_html(
            run,
            run_roots[run.run_id],
            copied_by_run.get(run.run_id, set()),
        )
    for relative, content in generated.items():
        _write_sanitized(target / relative, content)
        written.append(relative.as_posix())
    return StaticExportResult(destination=target, files=tuple(sorted(written)))


def _validated_run_root(run: AgentRunRecord, suite_root: Path) -> Path:
    raw = Path(run.artifact_directory)
    if raw.is_symlink():
        raise ValueError(f"agent artifact root must not be a symlink: {run.run_id}")
    absolute = raw.absolute()
    if not absolute.is_relative_to(suite_root):
        raise ValueError(f"agent artifacts escape suite root: {run.run_id}")
    _reject_symlink_components(absolute, suite_root)
    resolved = raw.resolve()
    if not resolved.is_dir() or not resolved.is_relative_to(suite_root):
        raise ValueError(f"agent artifacts escape suite root: {run.run_id}")
    return resolved


def _copy_plan(
    suite_root: Path,
    runs: tuple[AgentRunRecord, ...],
    run_roots: dict[str, Path],
) -> tuple[tuple[Path, Path], ...]:
    plan: list[tuple[Path, Path]] = []
    for name in ("suite-report.html", "suite-report.json"):
        source = suite_root / name
        if source.exists():
            plan.append((_validated_file(source, suite_root), Path(name)))
    for run in runs:
        root = run_roots[run.run_id]
        destination = Path("agent-runs") / run.run_id
        for name in _RUN_FILES:
            source = root / name
            if source.exists():
                plan.append((_validated_file(source, root), destination / name))
        commands = root / "commands"
        if commands.exists():
            if commands.is_symlink() or not commands.is_dir():
                raise ValueError(f"unsafe command artifact directory: {run.run_id}")
            for source in sorted(commands.iterdir()):
                if _COMMAND_FILE.fullmatch(source.name):
                    plan.append(
                        (
                            _validated_file(source, root),
                            destination / "commands" / source.name,
                        )
                    )
    return tuple(plan)


def _validated_file(path: Path, root: Path) -> Path:
    if path.is_symlink():
        raise ValueError(f"refusing symlinked artifact: {path}")
    _reject_symlink_components(path.absolute(), root)
    resolved = path.resolve()
    if not resolved.is_file() or not resolved.is_relative_to(root):
        raise ValueError(f"artifact escapes managed root: {path}")
    return resolved


def _reject_symlink_components(path: Path, root: Path) -> None:
    relative = path.relative_to(root)
    current = root
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError(f"refusing symlinked artifact path: {current}")


def _copied_paths_by_run(
    plan: tuple[tuple[Path, Path], ...], runs: tuple[AgentRunRecord, ...]
) -> dict[str, set[str]]:
    copied: dict[str, set[str]] = {run.run_id: set() for run in runs}
    for _source, destination in plan:
        parts = destination.parts
        if len(parts) >= 3 and parts[0] == "agent-runs" and parts[1] in copied:
            copied[parts[1]].add(Path(*parts[2:]).as_posix())
    return copied


def _write_sanitized(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    safe = scan_and_redact(content, f"static-export:{path.name}").text
    path.write_text(safe, encoding="utf-8")


def _index_html(suite_name: str, suite_run_id: str, runs: tuple[AgentRunRecord, ...]) -> str:
    agent_rows = "".join(
        "<tr>"
        f"<td>{html.escape(run.agent_name)}</td><td>{html.escape(run.task_id)}</td>"
        f"<td>{run.attempt}</td><td>{html.escape(run.status)}</td>"
        f"<td>{run.final_score:.2f}</td>"
        f'<td><a href="agent-runs/{quote(run.run_id)}/timeline.html">timeline</a> · '
        f'<a href="agent-runs/{quote(run.run_id)}/report.html">report</a></td></tr>'
        for run in runs
    )
    body = f"""<h1>{html.escape(suite_name)}</h1><p><code>{html.escape(suite_run_id)}</code></p>
<nav><a href="suite-report.html">Suite report</a> · <a href="comparison.html">Comparison</a> ·
<a href="reliability.html">Reliability</a> · <a href="trust.html">Trust</a></nav>
<h2>Agent attempts</h2><table><thead><tr><th>Agent</th><th>Task</th><th>Attempt</th>
<th>Status</th><th>Score</th><th>Evidence</th></tr></thead><tbody>{agent_rows}</tbody></table>"""
    return _page("CodeTrials static report", body)


def _comparison_html(items: tuple[AgentComparison, ...]) -> str:
    rows = "".join(
        f"<tr><td>{item.rank}</td><td>{html.escape(item.agent_name)}</td>"
        f"<td>{item.attempts}</td><td>{item.pass_rate:.0%}</td>"
        f"<td>{item.mean_score:.2f}</td><td>{item.median_score:.2f}</td>"
        f"<td>{html.escape(item.risk_level)}</td><td>{html.escape(item.verdict)}</td></tr>"
        for item in items
    )
    return _page(
        "Agent comparison",
        "<h1>Agent comparison</h1><p><a href=\"index.html\">Index</a></p>"
        "<table><thead><tr><th>Rank</th><th>Agent</th><th>Attempts</th><th>Pass rate</th>"
        f"<th>Mean</th><th>Median</th><th>Risk</th><th>Verdict</th></tr></thead><tbody>{rows}</tbody></table>",
    )


def _reliability_html(items: tuple[ReliabilityProfile, ...]) -> str:
    rows = "".join(
        f"<tr><td>{html.escape(item.agent_name)}</td><td>{html.escape(item.task_id)}</td>"
        f"<td>{item.attempts}</td><td>{item.pass_rate:.0%}</td>"
        f"<td>{item.score_range:.2f}</td><td>{'yes' if item.flaky else 'no'}</td>"
        f"<td>{html.escape(item.confidence)}</td></tr>"
        for item in items
    )
    return _page(
        "Reliability",
        "<h1>Reliability</h1><p><a href=\"index.html\">Index</a></p>"
        "<table><thead><tr><th>Agent</th><th>Task</th><th>Attempts</th><th>Pass rate</th>"
        "<th>Score range</th><th>Flaky</th><th>Confidence</th></tr></thead>"
        f"<tbody>{rows}</tbody></table>",
    )


def _trust_html(
    items: tuple[TrustProfile, ...], recommendations: tuple[TagRecommendation, ...]
) -> str:
    rows = "".join(
        f"<tr><td>{html.escape(item.agent_name)}</td><td>{html.escape(item.tag)}</td>"
        f"<td>{item.pass_rate:.0%}</td><td>{item.mean_score:.2f}</td>"
        f"<td>{html.escape(item.risk_level)}</td><td>{html.escape(item.verdict)}</td></tr>"
        for item in items
    )
    recommendation_rows = "".join(
        f"<li>{html.escape(item.tag)}: "
        f"{html.escape(item.agent_name or 'None')}</li>"
        for item in recommendations
    )
    return _page(
        "Trust profiles",
        "<h1>Trust profiles</h1><p><a href=\"index.html\">Index</a></p>"
        "<table><thead><tr><th>Agent</th><th>Tag</th><th>Pass rate</th><th>Score</th>"
        f"<th>Risk</th><th>Verdict</th></tr></thead><tbody>{rows}</tbody></table>"
        f"<h2>Recommendations</h2><ul>{recommendation_rows}</ul>",
    )


def _timeline_html(run: AgentRunRecord, run_root: Path, copied: set[str]) -> str:
    try:
        entries = build_timeline(parse_trace(run_root / "trace.jsonl"))
    except TraceParseError:
        return _page(
            f"Timeline · {run.agent_name}",
            "<h1>Trace unavailable</h1><p>This run may predate v0.3 tracing.</p>",
        )
    rows: list[str] = []
    for entry in entries:
        links = " · ".join(
            f'<a href="{quote(path, safe="/")}">{html.escape(path)}</a>'
            for path in entry.artifact_paths
            if path in copied
        ) or "—"
        rows.append(
            f"<tr><td>{format_elapsed(entry.elapsed_ms)}</td>"
            f"<td>{html.escape(entry.event.type)}</td>"
            f"<td>{html.escape(entry.summary)}</td><td>{links}</td></tr>"
        )
    body = (
        f"<h1>{html.escape(run.agent_name)} / {html.escape(run.task_id)} / "
        f"attempt {run.attempt}</h1><p><a href=\"../../index.html\">Index</a> · "
        "<a href=\"report.html\">Run report</a></p>"
        "<table><thead><tr><th>Elapsed</th><th>Event</th><th>Summary</th><th>Artifacts</th>"
        f"</tr></thead><tbody>{''.join(rows)}</tbody></table>"
    )
    return _page("Execution timeline", body)


def _page(title: str, body: str) -> str:
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<style>body{{font:16px system-ui;max-width:1200px;margin:auto;padding:2rem;line-height:1.5}}
table{{width:100%;border-collapse:collapse}}
th,td{{padding:.65rem;border-bottom:1px solid #aaa;text-align:left;vertical-align:top}}
code{{overflow-wrap:anywhere}}a{{color:#2675d8}}</style></head><body>{body}</body></html>"""
