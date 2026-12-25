# ruff: noqa: E501
"""Suite-level aggregation and offline reports."""

from __future__ import annotations

import html
import json
import statistics
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from codetrials.analysis import ComparisonResult, ReliabilityResult, TrustResult
from codetrials.cost.model import cost_per_pass, priced
from codetrials.report.manager_summary import ManagerSummary, build_manager_summary
from codetrials.report.trials import TrialSummary, matched_trials, render_trials
from codetrials.results import RunResult, SuiteRunResult


@dataclass(frozen=True, slots=True)
class AgentSummary:
    rank: int
    agent: str
    total_runs: int
    passed_runs: int
    failed_runs: int
    blocked_runs: int
    pass_rate: float
    average_score: float
    average_duration_ms: float
    average_risk_penalty: float
    total_cost_usd: float | None
    cost_coverage: float
    cost_per_passed_run_usd: float | None
    cost_per_score_point_usd: float | None
    recommendation: str


def build_leaderboard(runs: tuple[RunResult, ...]) -> tuple[AgentSummary, ...]:
    names = sorted({run.agent_name for run in runs})
    unranked: list[AgentSummary] = []
    for name in names:
        agent_runs = [run for run in runs if run.agent_name == name]
        passed = sum(run.status == "passed" for run in agent_runs)
        blocked = sum(run.status == "blocked" for run in agent_runs)
        known_cost_runs = [run for run in agent_runs if priced(run.cost_available, run.estimated_cost_usd)]
        known_cost = sum(run.estimated_cost_usd or 0 for run in known_cost_runs)
        known_score = sum(run.score.final_score for run in known_cost_runs)
        unranked.append(
            AgentSummary(
                rank=0,
                agent=name,
                total_runs=len(agent_runs),
                passed_runs=passed,
                failed_runs=sum(run.status in {"failed", "error"} for run in agent_runs),
                blocked_runs=blocked,
                pass_rate=passed / len(agent_runs),
                average_score=statistics.fmean(run.score.final_score for run in agent_runs),
                average_duration_ms=statistics.fmean(run.duration_ms for run in agent_runs),
                average_risk_penalty=statistics.fmean(
                    run.score.risk_penalty for run in agent_runs
                ),
                total_cost_usd=known_cost if known_cost_runs else None,
                cost_coverage=len(known_cost_runs) / len(agent_runs),
                cost_per_passed_run_usd=cost_per_pass(
                    known_cost, passed, len(known_cost_runs), len(agent_runs)
                ),
                cost_per_score_point_usd=(known_cost / known_score if known_score and len(known_cost_runs) == len(agent_runs) else None),
                recommendation="",
            )
        )
    ordered = sorted(
        unranked,
        key=lambda item: (
            -item.pass_rate,
            -item.average_score,
            item.average_risk_penalty,
            item.average_duration_ms,
            item.agent,
        ),
    )
    ranked: list[AgentSummary] = []
    winner_assigned = False
    for rank, item in enumerate(ordered, start=1):
        if item.blocked_runs:
            recommendation = "Blocked by policy"
        elif not item.passed_runs:
            recommendation = "Not recommended"
        elif not winner_assigned:
            recommendation = "Best overall"
            winner_assigned = True
        else:
            recommendation = "Candidate"
        ranked.append(replace(item, rank=rank, recommendation=recommendation))
    return tuple(ranked)


def write_suite_reports(
    result: SuiteRunResult,
    *,
    comparison: ComparisonResult | None = None,
    reliability: ReliabilityResult | None = None,
    trust: TrustResult | None = None,
) -> tuple[Path, Path]:
    root = Path(result.artifact_directory)
    root.mkdir(parents=True, exist_ok=True)
    leaderboard = build_leaderboard(result.runs)
    summary = build_manager_summary(result, comparison, reliability, trust)
    trials = tuple(row for k in (1, 2, 3) for row in matched_trials(result.runs, k))
    payload = _payload(result, leaderboard, comparison, reliability, trust, summary, trials)
    json_path = root / "suite-report.json"
    html_path = root / "suite-report.html"
    json_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    html_path.write_text(
        _html(result, leaderboard, comparison, reliability, trust, summary, trials), encoding="utf-8"
    )
    return json_path, html_path


def _payload(
    result: SuiteRunResult,
    leaderboard: tuple[AgentSummary, ...],
    comparison: ComparisonResult | None,
    reliability: ReliabilityResult | None,
    trust: TrustResult | None,
    summary: ManagerSummary,
    trials: tuple[TrialSummary, ...],
) -> dict[str, object]:
    return {
        "schema_version": "0.4",
        "manager_summary": asdict(summary),
        "suite_run_id": result.suite_run_id,
        "suite_name": result.suite_name,
        "status": result.status,
        "started_at": result.started_at,
        "finished_at": result.finished_at,
        "average_score": result.average_score,
        "counts": {
            status: sum(run.status == status for run in result.runs)
            for status in ("passed", "failed", "blocked", "error")
        },
        "leaderboard": [asdict(item) for item in leaderboard],
        "matched_trials": [asdict(item) for item in trials],
        "comparison": None if comparison is None else asdict(comparison),
        "reliability": None if reliability is None else asdict(reliability),
        "trust": None if trust is None else asdict(trust),
        "agent_tasks": _agent_task_statistics(result.runs),
        "runs": [
            {
                "agent": run.agent_name,
                "task": run.task_id,
                "attempt": run.attempt,
                "status": run.status,
                "score": run.score.final_score,
                "risk": run.score.risk_penalty,
                "duration_ms": run.duration_ms,
                "sandbox": run.sandbox,
                "report": str(Path(run.artifact_directory) / "report.html"),
            }
            for run in result.runs
        ],
    }


def _agent_task_statistics(runs: tuple[RunResult, ...]) -> list[dict[str, object]]:
    groups = sorted({(run.agent_name, run.task_id) for run in runs})
    rows: list[dict[str, object]] = []
    for agent, task in groups:
        items = [run for run in runs if run.agent_name == agent and run.task_id == task]
        scores = [run.score.final_score for run in items]
        best = max(items, key=lambda run: run.score.final_score)
        worst = min(items, key=lambda run: run.score.final_score)
        rows.append(
            {
                "agent": agent,
                "task": task,
                "attempts": len(items),
                "pass_rate": sum(run.status == "passed" for run in items) / len(items),
                "best_score": max(scores),
                "average_score": statistics.fmean(scores),
                "variance": statistics.pvariance(scores),
                "best_attempt_id": best.run_id,
                "worst_attempt_id": worst.run_id,
            }
        )
    return rows


def _summary_html(summary: ManagerSummary) -> str:
    def _list(items: tuple[str, ...]) -> str:
        return "".join(f"<li>{html.escape(item)}</li>" for item in items) or "<li>—</li>"

    return (
        "<section><h2>Executive summary</h2>"
        f"<p><strong>{html.escape(summary.headline)}</strong></p>"
        "<h3>Recommendations</h3><ul>"
        f"{_list(summary.recommendations)}</ul>"
        "<h3>Key findings</h3><ul>"
        f"{_list(summary.key_findings)}</ul>"
        "<h3>Next actions</h3><ul>"
        f"{_list(summary.next_actions)}</ul></section>"
    )


def _html(
    result: SuiteRunResult,
    leaderboard: tuple[AgentSummary, ...],
    comparison: ComparisonResult | None,
    reliability: ReliabilityResult | None,
    trust: TrustResult | None,
    summary: ManagerSummary,
    trials: tuple[TrialSummary, ...],
) -> str:
    rows = "".join(
        f"<tr><td>{item.rank}</td><td>{html.escape(item.agent)}</td>"
        f"<td>{item.pass_rate:.0%}</td><td>{item.average_score:.2f}</td>"
        f"<td>{item.average_risk_penalty:.2f}</td>"
        f"<td>{item.average_duration_ms:.0f} ms</td>"
        f"<td>{html.escape(item.recommendation)}</td></tr>"
        for item in leaderboard
    )
    comparison_rows = "" if comparison is None else "".join(
        f"<tr><td>{item.rank}</td><td>{html.escape(item.agent_name)}</td>"
        f"<td>{item.attempts}</td><td>{item.pass_rate:.0%}</td>"
        f"<td>{item.mean_score:.2f}</td><td>{item.median_score:.2f}</td>"
        f"<td>{item.risk_level} ({item.average_risk_penalty:.2f})</td>"
        f"<td>{item.average_files_changed:.1f} / {item.average_lines_changed:.1f}</td>"
        f"<td>{html.escape(item.verdict)}</td></tr>"
        for item in comparison.agents
    )
    comparison_section = "" if comparison is None else (
        "<h2>Agent comparison</h2>"
        f"<p>Recommended: <strong>{html.escape(comparison.recommended_agent or 'None')}</strong></p>"
        "<table><thead><tr><th>Rank</th><th>Agent</th><th>Attempts</th><th>Pass Rate</th>"
        "<th>Mean</th><th>Median</th><th>Risk</th><th>Files / Lines</th><th>Verdict</th>"
        f"</tr></thead><tbody>{comparison_rows}</tbody></table>"
    )
    reliability_rows = "" if reliability is None else "".join(
        f"<tr><td>{html.escape(item.agent_name)}</td><td>{html.escape(item.task_id)}</td>"
        f"<td>{item.attempts}</td><td>{item.pass_rate:.0%}</td>"
        f"<td>{item.mean_score:.2f} / {item.median_score:.2f}</td>"
        f"<td>{item.score_stddev:.2f} / {item.score_range:.2f}</td>"
        f"<td>{item.duration_variance:.2f}</td>"
        f"<td>{'yes' if item.flaky else 'no'}</td>"
        f"<td>{html.escape(item.confidence)}</td></tr>"
        for item in reliability.profiles
    )
    reliability_section = "" if reliability is None else (
        "<h2>Reliability</h2>"
        f"<p>Flaky agent/task pairs: <strong>{reliability.flaky_task_count}</strong></p>"
        "<table><thead><tr><th>Agent</th><th>Task</th><th>Attempts</th><th>Pass Rate</th>"
        "<th>Mean / Median</th><th>Stddev / Range</th><th>Duration Variance</th>"
        f"<th>Flaky</th><th>Confidence</th></tr></thead><tbody>{reliability_rows}</tbody></table>"
    )
    trust_rows = "" if trust is None else "".join(
        f"<tr><td>{html.escape(item.agent_name)}</td><td>{html.escape(item.tag)}</td>"
        f"<td>{item.attempts}</td><td>{item.pass_rate:.0%}</td><td>{item.mean_score:.2f}</td>"
        f"<td>{item.risk_level}</td><td>{item.critical_finding_frequency:.0%}</td>"
        f"<td>{item.confidence}</td><td>{item.verdict}</td></tr>"
        for item in trust.profiles
    )
    recommendation_items = "" if trust is None else "".join(
        f"<li><strong>{html.escape(item.tag)}</strong>: "
        f"{html.escape(item.agent_name or 'None')} ({html.escape(item.verdict)})</li>"
        for item in trust.recommendations
    )
    trust_section = "" if trust is None else (
        "<h2>Trust profiles</h2>"
        "<table><thead><tr><th>Agent</th><th>Tag</th><th>Attempts</th><th>Pass Rate</th>"
        "<th>Score</th><th>Risk</th><th>Critical</th><th>Confidence</th><th>Verdict</th>"
        f"</tr></thead><tbody>{trust_rows}</tbody></table>"
        f"<h3>Recommended agent by task type</h3><ul>{recommendation_items}</ul>"
    )
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>CodeTrials · {html.escape(result.suite_name)}</title>
<style>body{{font:16px system-ui;max-width:1100px;margin:auto;padding:2rem}}table{{width:100%;border-collapse:collapse}}th,td{{padding:.7rem;border-bottom:1px solid #888;text-align:left}}</style>
</head><body><h1>{html.escape(result.suite_name)}</h1>
<p><code>{html.escape(result.suite_run_id)}</code> · {result.status} · average {result.average_score:.2f}</p>
{_summary_html(summary)}
{comparison_section}
{reliability_section}
{render_trials(trials)}
{trust_section}
<h2>Leaderboard</h2>
<table><thead><tr><th>Rank</th><th>Agent</th><th>Pass Rate</th><th>Avg Score</th><th>Avg Risk</th><th>Avg Duration</th><th>Recommendation</th></tr></thead><tbody>{rows}</tbody></table>
</body></html>"""
