"""PR-ready Markdown export built entirely from local persisted evidence."""

from __future__ import annotations

from pathlib import Path

from codetrials.analysis import analyze_reliability, analyze_trust, compare_suite
from codetrials.db import RunRepository
from codetrials.policy import active_pack
from codetrials.risk import scan_and_redact


def build_github_comment(history: RunRepository, suite_run_id: str) -> str:
    suite = history.get_suite_run(suite_run_id)
    if suite is None:
        raise ValueError(f"unknown suite run: {suite_run_id}")
    comparison = compare_suite(history, suite.id)
    reliability = analyze_reliability(history, suite.id)
    trust = analyze_trust(history, suite.id)
    pack = active_pack(history.repo_root)
    lines = [
        "## CodeTrials Reliability Report",
        "",
        f"**Suite:** {_text(suite.suite_name)}  ",
        f"**Suite run:** `{_code(suite.id)}`  ",
        f"**Status:** **{_text(suite.status)}**",
        *([f"**Active policy pack:** {_text(pack)}  "] if pack else []),
        "",
        "### Agent comparison",
        "",
        "| Rank | Agent | Attempts | Pass rate | Mean | Median | Risk | "
        "Duration | Cost | Verdict |",
        "|---:|---|---:|---:|---:|---:|---|---:|---:|---|",
    ]
    lines.extend(
        "| "
        + " | ".join(
            (
                str(item.rank),
                _cell(item.agent_name),
                str(item.attempts),
                f"{item.pass_rate:.0%}",
                f"{item.mean_score:.2f}",
                f"{item.median_score:.2f}",
                f"{_cell(item.risk_level)} ({item.average_risk_penalty:.2f})",
                f"{item.mean_duration_ms:.0f} ms",
                "—" if item.known_cost_usd is None else f"${item.known_cost_usd:.4f}",
                _cell(item.verdict),
            )
        )
        + " |"
        for item in comparison.agents
    )
    lines.extend(
        (
            "",
            f"**Recommended overall:** {_text(comparison.recommended_agent or 'None')}",
            "",
            "### Reliability",
            "",
            "| Agent | Task | Attempts | Pass rate | Score range | Flaky | Confidence |",
            "|---|---|---:|---:|---:|---|---|",
        )
    )
    lines.extend(
        f"| {_cell(item.agent_name)} | {_cell(item.task_id)} | {item.attempts} | "
        f"{item.pass_rate:.0%} | {item.score_range:.2f} | "
        f"{'yes' if item.flaky else 'no'} | {_cell(item.confidence)} |"
        for item in reliability.profiles
    )
    lines.extend(
        (
            "",
            "### Trust profiles",
            "",
            "| Agent | Tag | Pass rate | Score | Risk | Critical | Confidence | Verdict |",
            "|---|---|---:|---:|---|---:|---|---|",
        )
    )
    lines.extend(
        f"| {_cell(item.agent_name)} | {_cell(item.tag)} | {item.pass_rate:.0%} | "
        f"{item.mean_score:.2f} | {_cell(item.risk_level)} | "
        f"{item.critical_finding_frequency:.0%} | {_cell(item.confidence)} | "
        f"{_cell(item.verdict)} |"
        for item in trust.profiles
    )
    lines.extend(("", "**Recommended agent by task type:**"))
    lines.extend(
        f"- **{_text(item.tag)}:** {_text(item.agent_name or 'None')} ({_text(item.verdict)})"
        for item in trust.recommendations
    )
    lines.extend(("", "### Risk highlights", ""))
    risks = _risk_summary(history, suite.id)
    if risks:
        lines.extend(
            f"- **{_text(category)} / {_text(severity)}:** {count} finding(s), "
            f"{blocking} blocking"
            for category, severity, count, blocking in risks
        )
    else:
        lines.append("- No risk findings were recorded.")
    lines.extend(("", "### Local evidence", ""))
    if suite.report_html_path:
        lines.append(f"- Offline suite report: `{_code(suite.report_html_path)}`")
    for run in history.list_agent_runs(suite.id):
        report = Path(run.artifact_directory) / "report.html"
        lines.append(
            f"- {_text(run.agent_name)} / {_text(run.task_id)} / attempt {run.attempt}: "
            f"`{_code(str(report))}`"
        )
    imported = _imported_findings(history.repo_root)
    if imported:
        lines.extend(("", "### Third-party findings (imported)", ""))
        lines.extend(
            f"- **{_text(tool)} / {_text(rule)}** ({_text(severity)}): {_text(message)}"
            for tool, rule, severity, message in imported
        )
    lines.extend(
        (
            "",
            "_Generated locally. No GitHub API call was made._",
            "",
        )
    )
    markdown = "\n".join(lines)
    return scan_and_redact(markdown, "github-comment.md").text


def _imported_findings(repo_root: Path) -> tuple[tuple[str, str, str, str], ...]:
    from codetrials.importers import ImportsStore

    try:
        findings = ImportsStore(repo_root).list()
    except Exception:
        return ()
    return tuple(
        (f.source_tool, f.rule_id, f.severity, f.message) for f in findings[:20]
    )


def write_github_comment(path: Path, content: str, *, force: bool = False) -> Path:
    destination = path.resolve()
    if destination.exists() and not force:
        raise FileExistsError(f"refusing to overwrite existing file: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(content, encoding="utf-8")
    return destination


def _risk_summary(
    history: RunRepository, suite_run_id: str
) -> tuple[tuple[str, str, int, int], ...]:
    with history.connect() as connection:
        rows = connection.execute(
            """SELECT rf.category, rf.severity, COUNT(*) AS finding_count,
                      SUM(rf.blocking) AS blocking_count
               FROM risk_findings rf
               JOIN agent_runs ar ON ar.id = rf.agent_run_id
               WHERE ar.suite_run_id = ?
               GROUP BY rf.category, rf.severity
               ORDER BY blocking_count DESC, finding_count DESC, rf.category""",
            (suite_run_id,),
        ).fetchall()
    return tuple(
        (
            str(row["category"]),
            str(row["severity"]),
            int(row["finding_count"]),
            int(row["blocking_count"]),
        )
        for row in rows
    )


def _cell(value: object) -> str:
    return _text(value).replace("|", "\\|")


def _text(value: object) -> str:
    return str(value).replace("\r", " ").replace("\n", " ").strip()


def _code(value: object) -> str:
    return _text(value).replace("`", "\\`")
