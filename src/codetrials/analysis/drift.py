"""Compare a suite run against the previous run of the same suite."""

from __future__ import annotations

import statistics
from dataclasses import dataclass
from typing import Literal

from codetrials.db import RunRepository
from codetrials.db.models import AgentRunRecord

Direction = Literal["improved", "regressed", "unchanged"]
_EPSILON = 1e-6


@dataclass(frozen=True, slots=True)
class MetricDelta:
    name: str
    previous: float
    current: float
    delta: float
    direction: Direction
    higher_is_better: bool


@dataclass(frozen=True, slots=True)
class DriftResult:
    suite_name: str
    current_run_id: str
    previous_run_id: str | None
    metrics: tuple[MetricDelta, ...]

    @property
    def has_previous(self) -> bool:
        return self.previous_run_id is not None

    @property
    def regressions(self) -> tuple[str, ...]:
        return tuple(item.name for item in self.metrics if item.direction == "regressed")

    @property
    def improvements(self) -> tuple[str, ...]:
        return tuple(item.name for item in self.metrics if item.direction == "improved")


@dataclass(frozen=True, slots=True)
class _Aggregate:
    pass_rate: float
    avg_score: float
    avg_risk_penalty: float
    avg_duration_ms: float
    flaky_rate: float


def analyze_drift(history: RunRepository, suite_run_id: str) -> DriftResult:
    suite = history.get_suite_run(suite_run_id)
    if suite is None:
        raise ValueError(f"unknown suite run: {suite_run_id}")
    current_runs = history.list_agent_runs(suite_run_id)
    current = _aggregate(current_runs)
    previous_record = history.get_previous_suite_run(suite.suite_name, suite.started_at)
    if previous_record is None:
        return DriftResult(
            suite_name=suite.suite_name,
            current_run_id=suite_run_id,
            previous_run_id=None,
            metrics=(),
        )
    previous = _aggregate(history.list_agent_runs(previous_record.id))
    metrics = (
        _delta("pass_rate", previous.pass_rate, current.pass_rate, higher_is_better=True),
        _delta("avg_score", previous.avg_score, current.avg_score, higher_is_better=True),
        _delta(
            "avg_risk_penalty",
            previous.avg_risk_penalty,
            current.avg_risk_penalty,
            higher_is_better=False,
        ),
        _delta(
            "avg_duration_ms",
            previous.avg_duration_ms,
            current.avg_duration_ms,
            higher_is_better=False,
        ),
        _delta("flaky_rate", previous.flaky_rate, current.flaky_rate, higher_is_better=False),
    )
    return DriftResult(
        suite_name=suite.suite_name,
        current_run_id=suite_run_id,
        previous_run_id=previous_record.id,
        metrics=metrics,
    )


def _aggregate(runs: tuple[AgentRunRecord, ...]) -> _Aggregate:
    if not runs:
        return _Aggregate(0.0, 0.0, 0.0, 0.0, 0.0)
    passed = sum(run.status == "passed" for run in runs)
    return _Aggregate(
        pass_rate=passed / len(runs),
        avg_score=statistics.fmean(run.final_score for run in runs),
        avg_risk_penalty=statistics.fmean(run.risk_penalty for run in runs),
        avg_duration_ms=statistics.fmean(run.duration_ms for run in runs),
        flaky_rate=_flaky_rate(runs),
    )


def _flaky_rate(runs: tuple[AgentRunRecord, ...]) -> float:
    groups: dict[tuple[str, str], list[bool]] = {}
    for run in runs:
        groups.setdefault((run.agent_name, run.task_id), []).append(run.status == "passed")
    if not groups:
        return 0.0
    flaky = sum(1 for outcomes in groups.values() if len(set(outcomes)) > 1)
    return flaky / len(groups)


def _delta(
    name: str, previous: float, current: float, *, higher_is_better: bool
) -> MetricDelta:
    delta = current - previous
    if abs(delta) <= _EPSILON:
        direction: Direction = "unchanged"
    elif (delta > 0) == higher_is_better:
        direction = "improved"
    else:
        direction = "regressed"
    return MetricDelta(
        name=name,
        previous=round(previous, 4),
        current=round(current, 4),
        delta=round(delta, 4),
        direction=direction,
        higher_is_better=higher_is_better,
    )
