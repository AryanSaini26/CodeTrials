"""Attempt-level reliability and flakiness analysis from SQLite evidence."""

from __future__ import annotations

import sqlite3
import statistics
from dataclasses import dataclass

from codetrials.db import RunRepository


@dataclass(frozen=True, slots=True)
class ReliabilityProfile:
    agent_name: str
    task_id: str
    attempts: int
    pass_count: int
    fail_count: int
    pass_rate: float
    majority_pass: bool
    all_pass: bool
    mean_score: float
    median_score: float
    score_stddev: float
    min_score: float
    max_score: float
    score_range: float
    mean_duration_ms: float
    duration_variance: float
    duration_stddev_ms: float
    verification_instability: tuple[str, ...]
    flaky: bool
    confidence: str


@dataclass(frozen=True, slots=True)
class ReliabilityResult:
    suite_run_id: str
    suite_name: str
    profiles: tuple[ReliabilityProfile, ...]
    flaky_task_count: int


@dataclass(frozen=True, slots=True)
class _Attempt:
    run_id: str
    agent_name: str
    task_id: str
    passed: bool
    score: float
    duration_ms: int


def analyze_reliability(
    history: RunRepository, suite_run_id: str
) -> ReliabilityResult:
    suite = history.get_suite_run(suite_run_id)
    if suite is None:
        raise ValueError(f"unknown suite run: {suite_run_id}")
    attempts, verification_states = _load_evidence(history, suite_run_id)
    if not attempts:
        raise ValueError("suite run has no agent attempts")
    groups = sorted({(attempt.agent_name, attempt.task_id) for attempt in attempts})
    profiles = tuple(
        _profile(
            agent_name,
            task_id,
            tuple(
                attempt
                for attempt in attempts
                if attempt.agent_name == agent_name and attempt.task_id == task_id
            ),
            verification_states,
        )
        for agent_name, task_id in groups
    )
    return ReliabilityResult(
        suite_run_id=suite.id,
        suite_name=suite.suite_name,
        profiles=profiles,
        flaky_task_count=sum(profile.flaky for profile in profiles),
    )


def _load_evidence(
    history: RunRepository, suite_run_id: str
) -> tuple[tuple[_Attempt, ...], dict[str, dict[str, bool]]]:
    with history.connect() as connection:
        attempt_rows = connection.execute(
            """SELECT id, agent_name, task_id, status, final_score, duration_ms
               FROM agent_runs WHERE suite_run_id = ? ORDER BY rowid""",
            (suite_run_id,),
        ).fetchall()
        verification_rows = connection.execute(
            """SELECT vr.agent_run_id, vr.name, vr.passed
               FROM verification_results vr
               JOIN agent_runs ar ON ar.id = vr.agent_run_id
               WHERE ar.suite_run_id = ? ORDER BY vr.rowid""",
            (suite_run_id,),
        ).fetchall()
    attempts = tuple(_attempt_from_row(row) for row in attempt_rows)
    states: dict[str, dict[str, bool]] = {}
    for row in verification_rows:
        states.setdefault(str(row["agent_run_id"]), {})[str(row["name"])] = bool(
            row["passed"]
        )
    return attempts, states


def _attempt_from_row(row: sqlite3.Row) -> _Attempt:
    return _Attempt(
        run_id=str(row["id"]),
        agent_name=str(row["agent_name"]),
        task_id=str(row["task_id"]),
        passed=str(row["status"]) == "passed",
        score=float(row["final_score"]),
        duration_ms=int(row["duration_ms"]),
    )


def _profile(
    agent_name: str,
    task_id: str,
    attempts: tuple[_Attempt, ...],
    verification_states: dict[str, dict[str, bool]],
) -> ReliabilityProfile:
    scores = tuple(attempt.score for attempt in attempts)
    durations = tuple(attempt.duration_ms for attempt in attempts)
    pass_count = sum(attempt.passed for attempt in attempts)
    switched = _switched_verifications(attempts, verification_states)
    score_range = max(scores) - min(scores)
    mixed_outcomes = 0 < pass_count < len(attempts)
    flaky = mixed_outcomes or score_range > 25 or bool(switched)
    score_stddev = statistics.pstdev(scores)
    duration_stddev = statistics.pstdev(durations)
    duration_mean = statistics.fmean(durations)
    duration_cv = duration_stddev / duration_mean if duration_mean else 0
    confidence = _confidence(
        attempts=len(attempts),
        flaky=flaky,
        score_stddev=score_stddev,
        duration_cv=duration_cv,
    )
    return ReliabilityProfile(
        agent_name=agent_name,
        task_id=task_id,
        attempts=len(attempts),
        pass_count=pass_count,
        fail_count=len(attempts) - pass_count,
        pass_rate=pass_count / len(attempts),
        majority_pass=pass_count > len(attempts) / 2,
        all_pass=pass_count == len(attempts),
        mean_score=statistics.fmean(scores),
        median_score=statistics.median(scores),
        score_stddev=score_stddev,
        min_score=min(scores),
        max_score=max(scores),
        score_range=score_range,
        mean_duration_ms=duration_mean,
        duration_variance=statistics.pvariance(durations),
        duration_stddev_ms=duration_stddev,
        verification_instability=switched,
        flaky=flaky,
        confidence=confidence,
    )


def _switched_verifications(
    attempts: tuple[_Attempt, ...],
    verification_states: dict[str, dict[str, bool]],
) -> tuple[str, ...]:
    names = sorted(
        {
            name
            for attempt in attempts
            for name in verification_states.get(attempt.run_id, {})
        }
    )
    return tuple(
        name
        for name in names
        if len(
            {
                verification_states[attempt.run_id][name]
                for attempt in attempts
                if name in verification_states.get(attempt.run_id, {})
            }
        )
        > 1
    )


def _confidence(
    *, attempts: int, flaky: bool, score_stddev: float, duration_cv: float
) -> str:
    if flaky or attempts == 1:
        return "low"
    if attempts >= 3 and score_stddev <= 5 and duration_cv <= 0.25:
        return "high"
    return "medium"
