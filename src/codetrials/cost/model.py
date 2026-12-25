"""Aggregate per-run costs into suite-level cost summaries."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from math import isfinite

from codetrials.db import RunRepository
from codetrials.db.models import AgentRunRecord


@dataclass(frozen=True, slots=True)
class CostBucket:
    """Cost rolled up for one agent or one task type."""

    key: str
    runs: int
    runs_with_cost: int
    total_cost_usd: float
    passed_runs: int

    @property
    def coverage(self) -> float:
        return self.runs_with_cost / self.runs if self.runs else 0.0

    @property
    def mean_cost_usd(self) -> float | None:
        if not self.runs_with_cost:
            return None
        return round(self.total_cost_usd / self.runs_with_cost, 6)


@dataclass(frozen=True, slots=True)
class CostReport:
    suite_run_id: str
    suite_name: str
    total_runs: int
    runs_with_cost: int
    total_cost_usd: float
    by_agent: tuple[CostBucket, ...]
    by_task_type: tuple[CostBucket, ...]

    @property
    def coverage(self) -> float:
        return self.runs_with_cost / self.total_runs if self.total_runs else 0.0


def summarize_costs(history: RunRepository, suite_run_id: str) -> CostReport:
    """Build a cost report for a suite run, bucketed by agent and task type."""
    suite = history.get_suite_run(suite_run_id)
    if suite is None:
        raise ValueError(f"unknown suite run: {suite_run_id}")
    runs = history.list_agent_runs(suite_run_id)
    if not runs:
        raise ValueError("no agent runs found for this suite")

    by_agent = _bucket(runs, key=lambda run: (run.agent_name,))
    by_task_type = _bucket(
        runs, key=lambda run: tuple(run.task_tags) or ("untagged",)
    )
    runs_with_cost = sum(_has_cost(run) for run in runs)
    total = round(sum(_cost(run) for run in runs), 6)
    return CostReport(
        suite_run_id=suite.id,
        suite_name=suite.suite_name,
        total_runs=len(runs),
        runs_with_cost=runs_with_cost,
        total_cost_usd=total,
        by_agent=by_agent,
        by_task_type=by_task_type,
    )


def priced(available: bool, value: float | None) -> bool:
    return available and value is not None and isfinite(value) and value >= 0


def cost_per_pass(total: float, passes: int, priced_runs: int, runs: int) -> float | None:
    return round(total / passes, 6) if passes and priced_runs == runs else None


def _has_cost(run: AgentRunRecord) -> bool:
    return priced(run.cost_available, run.estimated_cost_usd)


def _cost(run: AgentRunRecord) -> float:
    return run.estimated_cost_usd or 0.0 if _has_cost(run) else 0.0


def _bucket(
    runs: tuple[AgentRunRecord, ...],
    *,
    key: Callable[[AgentRunRecord], tuple[str, ...]],
) -> tuple[CostBucket, ...]:
    grouped: dict[str, list[AgentRunRecord]] = {}
    for run in runs:
        for label in key(run):
            grouped.setdefault(label, []).append(run)
    buckets: list[CostBucket] = []
    for label in sorted(grouped):
        members = grouped[label]
        with_cost = sum(_has_cost(run) for run in members)
        buckets.append(
            CostBucket(
                key=label,
                runs=len(members),
                runs_with_cost=with_cost,
                total_cost_usd=round(sum(_cost(run) for run in members), 6),
                passed_runs=sum(run.status == "passed" for run in members),
            )
        )
    return tuple(buckets)
