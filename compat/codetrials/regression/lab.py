"""Case-level regression detection between two suite runs.

`analyze_drift` tells you whether aggregate metrics moved. The regression lab is
granular: for each agent x task pair it reports the *transition* — did something
that used to pass start failing (a regression), or vice-versa (a fix)? This is
what you gate a release on.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass
from typing import Literal

from codetrials.db import RunRepository
from codetrials.db.models import AgentRunRecord

Transition = Literal[
    "regression", "fix", "stable-pass", "stable-fail", "new", "removed"
]

# A pair "passes" when a majority of its attempts passed.
_PASS_THRESHOLD = 0.5


@dataclass(frozen=True, slots=True)
class RegressionCase:
    agent_name: str
    task_id: str
    baseline_pass_rate: float | None
    candidate_pass_rate: float | None
    baseline_score: float | None
    candidate_score: float | None
    transition: Transition

    @property
    def score_delta(self) -> float | None:
        if self.baseline_score is None or self.candidate_score is None:
            return None
        return round(self.candidate_score - self.baseline_score, 2)


@dataclass(frozen=True, slots=True)
class RegressionReport:
    baseline_run_id: str
    candidate_run_id: str
    suite_name: str
    cases: tuple[RegressionCase, ...]

    @property
    def regressions(self) -> tuple[RegressionCase, ...]:
        return tuple(c for c in self.cases if c.transition == "regression")

    @property
    def fixes(self) -> tuple[RegressionCase, ...]:
        return tuple(c for c in self.cases if c.transition == "fix")

    @property
    def has_regressions(self) -> bool:
        return bool(self.regressions)

    def counts(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for case in self.cases:
            counts[case.transition] = counts.get(case.transition, 0) + 1
        return counts


@dataclass(frozen=True, slots=True)
class _PairStats:
    pass_rate: float
    mean_score: float


def compare_runs(
    history: RunRepository, baseline_run_id: str, candidate_run_id: str
) -> RegressionReport:
    """Compare two suite runs case-by-case (by agent x task)."""
    baseline_suite = history.get_suite_run(baseline_run_id)
    candidate_suite = history.get_suite_run(candidate_run_id)
    if baseline_suite is None:
        raise ValueError(f"unknown baseline suite run: {baseline_run_id}")
    if candidate_suite is None:
        raise ValueError(f"unknown candidate suite run: {candidate_run_id}")

    baseline = _pairs(history.list_agent_runs(baseline_run_id))
    candidate = _pairs(history.list_agent_runs(candidate_run_id))
    keys = sorted(set(baseline) | set(candidate))

    cases: list[RegressionCase] = []
    for key in keys:
        before = baseline.get(key)
        after = candidate.get(key)
        cases.append(
            RegressionCase(
                agent_name=key[0],
                task_id=key[1],
                baseline_pass_rate=None if before is None else before.pass_rate,
                candidate_pass_rate=None if after is None else after.pass_rate,
                baseline_score=None if before is None else before.mean_score,
                candidate_score=None if after is None else after.mean_score,
                transition=_transition(before, after),
            )
        )
    return RegressionReport(
        baseline_run_id=baseline_run_id,
        candidate_run_id=candidate_run_id,
        suite_name=candidate_suite.suite_name,
        cases=tuple(cases),
    )


def _pairs(runs: tuple[AgentRunRecord, ...]) -> dict[tuple[str, str], _PairStats]:
    grouped: dict[tuple[str, str], list[AgentRunRecord]] = {}
    for run in runs:
        grouped.setdefault((run.agent_name, run.task_id), []).append(run)
    stats: dict[tuple[str, str], _PairStats] = {}
    for key, members in grouped.items():
        pass_rate = sum(run.status == "passed" for run in members) / len(members)
        mean_score = statistics.fmean(run.final_score for run in members)
        stats[key] = _PairStats(pass_rate=pass_rate, mean_score=round(mean_score, 2))
    return stats


def _transition(before: _PairStats | None, after: _PairStats | None) -> Transition:
    if before is None:
        return "new"
    if after is None:
        return "removed"
    before_pass = before.pass_rate >= _PASS_THRESHOLD
    after_pass = after.pass_rate >= _PASS_THRESHOLD
    if before_pass and not after_pass:
        return "regression"
    if not before_pass and after_pass:
        return "fix"
    return "stable-pass" if after_pass else "stable-fail"
