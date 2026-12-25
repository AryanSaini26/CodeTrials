"""Shared agent comparison projections loaded from SQLite history."""

from __future__ import annotations

import sqlite3
import statistics
from contextlib import closing
from dataclasses import dataclass, replace

from codetrials.db import RunRepository


@dataclass(frozen=True, slots=True)
class AgentComparison:
    rank: int
    agent_name: str
    attempts: int
    passed_attempts: int
    pass_rate: float
    mean_score: float
    median_score: float
    best_score: float
    worst_score: float
    mean_duration_ms: float
    known_cost_usd: float | None
    cost_coverage: float
    blocking_findings: int
    secret_findings: int
    risky_file_changes: int
    average_files_changed: float
    average_lines_changed: float
    average_risk_penalty: float
    risk_level: str
    verdict: str


@dataclass(frozen=True, slots=True)
class ComparisonResult:
    suite_run_id: str
    suite_name: str
    task_filter: str | None
    agents: tuple[AgentComparison, ...]
    recommended_agent: str | None


@dataclass(frozen=True, slots=True)
class _Attempt:
    agent_name: str
    task_id: str
    status: str
    score: float
    duration_ms: int
    risk_penalty: float
    estimated_cost_usd: float | None
    cost_available: bool
    files_changed: int
    lines_changed: int
    blocking_findings: int
    secret_findings: int
    risky_file_changes: int


def compare_suite(
    history: RunRepository,
    suite_run_id: str,
    *,
    task_id: str | None = None,
    agent_names: tuple[str, ...] = (),
) -> ComparisonResult:
    """Compare selected attempts using persisted evidence only."""
    suite = history.get_suite_run(suite_run_id)
    if suite is None:
        raise ValueError(f"unknown suite run: {suite_run_id}")
    requested = set(agent_names)
    attempts = tuple(
        attempt
        for attempt in _load_attempts(history, suite_run_id)
        if (task_id is None or attempt.task_id == task_id)
        and (not requested or attempt.agent_name in requested)
    )
    if not attempts:
        raise ValueError("no agent runs match the comparison filters")
    comparisons = [_aggregate(name, attempts) for name in sorted({a.agent_name for a in attempts})]
    ordered = sorted(
        comparisons,
        key=lambda item: (
            -item.pass_rate,
            -item.mean_score,
            item.average_risk_penalty,
            item.mean_duration_ms,
            item.agent_name,
        ),
    )
    recommended = next(
        (
            item.agent_name
            for item in ordered
            if item.passed_attempts > 0 and item.blocking_findings == 0
        ),
        None,
    )
    ranked = tuple(
        replace(item, rank=rank, verdict=_verdict(item, recommended))
        for rank, item in enumerate(ordered, start=1)
    )
    return ComparisonResult(
        suite_run_id=suite.id,
        suite_name=suite.suite_name,
        task_filter=task_id,
        agents=ranked,
        recommended_agent=recommended,
    )


def _load_attempts(history: RunRepository, suite_run_id: str) -> tuple[_Attempt, ...]:
    with closing(history.connect()) as connection, connection:
        rows = connection.execute(
            """SELECT
                ar.agent_name, ar.task_id, ar.status, ar.final_score, ar.duration_ms,
                ar.risk_penalty, ar.estimated_cost_usd, ar.cost_available,
                COALESCE(ds.files_changed, 0) AS files_changed,
                COALESCE(ds.lines_added, 0) + COALESCE(ds.lines_deleted, 0) AS lines_changed,
                (SELECT COUNT(*) FROM risk_findings rf
                 WHERE rf.agent_run_id = ar.id AND rf.blocking = 1) AS blocking_findings,
                (SELECT COUNT(*) FROM risk_findings rf
                 WHERE rf.agent_run_id = ar.id AND rf.category = 'secret_detected')
                 AS secret_findings,
                (SELECT COUNT(DISTINCT rf.file_path) FROM risk_findings rf
                 WHERE rf.agent_run_id = ar.id AND rf.file_path IS NOT NULL)
                 AS risky_file_changes
               FROM agent_runs ar
               LEFT JOIN diff_summaries ds ON ds.agent_run_id = ar.id
               WHERE ar.suite_run_id = ?
               ORDER BY ar.rowid""",
            (suite_run_id,),
        ).fetchall()
    return tuple(_attempt_from_row(row) for row in rows)


def _attempt_from_row(row: sqlite3.Row) -> _Attempt:
    cost = row["estimated_cost_usd"]
    return _Attempt(
        agent_name=str(row["agent_name"]),
        task_id=str(row["task_id"]),
        status=str(row["status"]),
        score=float(row["final_score"]),
        duration_ms=int(row["duration_ms"]),
        risk_penalty=float(row["risk_penalty"]),
        estimated_cost_usd=None if cost is None else float(cost),
        cost_available=bool(row["cost_available"]),
        files_changed=int(row["files_changed"]),
        lines_changed=int(row["lines_changed"]),
        blocking_findings=int(row["blocking_findings"]),
        secret_findings=int(row["secret_findings"]),
        risky_file_changes=int(row["risky_file_changes"]),
    )


def _aggregate(agent_name: str, attempts: tuple[_Attempt, ...]) -> AgentComparison:
    items = tuple(attempt for attempt in attempts if attempt.agent_name == agent_name)
    scores = tuple(item.score for item in items)
    known_costs = tuple(
        item.estimated_cost_usd
        for item in items
        if item.cost_available and item.estimated_cost_usd is not None
    )
    passed = sum(item.status == "passed" for item in items)
    average_risk = statistics.fmean(item.risk_penalty for item in items)
    return AgentComparison(
        rank=0,
        agent_name=agent_name,
        attempts=len(items),
        passed_attempts=passed,
        pass_rate=passed / len(items),
        mean_score=statistics.fmean(scores),
        median_score=statistics.median(scores),
        best_score=max(scores),
        worst_score=min(scores),
        mean_duration_ms=statistics.fmean(item.duration_ms for item in items),
        known_cost_usd=sum(known_costs) if known_costs else None,
        cost_coverage=len(known_costs) / len(items),
        blocking_findings=sum(item.blocking_findings for item in items),
        secret_findings=sum(item.secret_findings for item in items),
        risky_file_changes=sum(item.risky_file_changes for item in items),
        average_files_changed=statistics.fmean(item.files_changed for item in items),
        average_lines_changed=statistics.fmean(item.lines_changed for item in items),
        average_risk_penalty=average_risk,
        risk_level=_risk_level(average_risk),
        verdict="",
    )


def _risk_level(penalty: float) -> str:
    if penalty <= 0:
        return "low"
    if penalty <= 10:
        return "medium"
    return "high"


def _verdict(item: AgentComparison, recommended: str | None) -> str:
    if item.blocking_findings:
        return "Blocked by policy"
    if not item.passed_attempts:
        return "No passing attempts"
    if item.agent_name == recommended:
        return "Recommended"
    if item.pass_rate >= 0.8:
        return "Strong candidate"
    return "Needs review"
