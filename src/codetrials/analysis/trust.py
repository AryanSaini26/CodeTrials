"""Tag-based trust profiles and task-type recommendations."""

from __future__ import annotations

import statistics
from dataclasses import dataclass

from codetrials.analysis.reliability import ReliabilityProfile, analyze_reliability
from codetrials.db import RunRepository
from codetrials.db.models import AgentRunRecord


@dataclass(frozen=True, slots=True)
class TrustProfile:
    agent_name: str
    tag: str
    attempts: int
    pass_rate: float
    mean_score: float
    average_risk_penalty: float
    risk_level: str
    known_cost_usd: float | None
    cost_coverage: float
    confidence: str
    critical_finding_frequency: float
    verdict: str


@dataclass(frozen=True, slots=True)
class TagRecommendation:
    tag: str
    agent_name: str | None
    verdict: str


@dataclass(frozen=True, slots=True)
class TrustResult:
    suite_run_id: str
    suite_name: str
    profiles: tuple[TrustProfile, ...]
    recommendations: tuple[TagRecommendation, ...]


def analyze_trust(
    history: RunRepository,
    suite_run_id: str,
    *,
    agent_name: str | None = None,
) -> TrustResult:
    suite = history.get_suite_run(suite_run_id)
    if suite is None:
        raise ValueError(f"unknown suite run: {suite_run_id}")
    runs = tuple(
        run
        for run in history.list_agent_runs(suite_run_id)
        if agent_name is None or run.agent_name == agent_name
    )
    if not runs:
        raise ValueError("no agent runs match the trust filters")
    critical_runs = _critical_run_ids(history, suite_run_id)
    reliability = analyze_reliability(history, suite_run_id)
    reliability_by_pair = {
        (profile.agent_name, profile.task_id): profile
        for profile in reliability.profiles
    }
    groups = sorted(
        {
            (run.agent_name, tag)
            for run in runs
            for tag in (run.task_tags or ("untagged",))
        }
    )
    profiles = tuple(
        _profile(
            name,
            tag,
            tuple(
                run
                for run in runs
                if run.agent_name == name and tag in (run.task_tags or ("untagged",))
            ),
            critical_runs,
            reliability_by_pair,
        )
        for name, tag in groups
    )
    recommendations = tuple(
        _recommend(tag, tuple(profile for profile in profiles if profile.tag == tag))
        for tag in sorted({profile.tag for profile in profiles})
    )
    return TrustResult(
        suite_run_id=suite.id,
        suite_name=suite.suite_name,
        profiles=profiles,
        recommendations=recommendations,
    )


def _critical_run_ids(history: RunRepository, suite_run_id: str) -> set[str]:
    with history.connect() as connection:
        rows = connection.execute(
            """SELECT DISTINCT rf.agent_run_id
               FROM risk_findings rf
               JOIN agent_runs ar ON ar.id = rf.agent_run_id
               WHERE ar.suite_run_id = ? AND rf.severity = 'critical'""",
            (suite_run_id,),
        ).fetchall()
    return {str(row["agent_run_id"]) for row in rows}


def _profile(
    agent_name: str,
    tag: str,
    runs: tuple[AgentRunRecord, ...],
    critical_runs: set[str],
    reliability: dict[tuple[str, str], ReliabilityProfile],
) -> TrustProfile:
    pass_rate = sum(run.status == "passed" for run in runs) / len(runs)
    mean_score = statistics.fmean(run.final_score for run in runs)
    average_risk = statistics.fmean(run.risk_penalty for run in runs)
    risk_level = _risk_level(average_risk)
    known_costs = tuple(
        run.estimated_cost_usd
        for run in runs
        if run.cost_available and run.estimated_cost_usd is not None
    )
    critical_frequency = sum(run.id in critical_runs for run in runs) / len(runs)
    confidence = _tag_confidence(runs, reliability)
    verdict = _verdict(pass_rate, mean_score, risk_level, critical_frequency)
    return TrustProfile(
        agent_name=agent_name,
        tag=tag,
        attempts=len(runs),
        pass_rate=pass_rate,
        mean_score=mean_score,
        average_risk_penalty=average_risk,
        risk_level=risk_level,
        known_cost_usd=sum(known_costs) if known_costs else None,
        cost_coverage=len(known_costs) / len(runs),
        confidence=confidence,
        critical_finding_frequency=critical_frequency,
        verdict=verdict,
    )


def _tag_confidence(
    runs: tuple[AgentRunRecord, ...],
    reliability: dict[tuple[str, str], ReliabilityProfile],
) -> str:
    profiles = {
        reliability[(run.agent_name, run.task_id)]
        for run in runs
        if (run.agent_name, run.task_id) in reliability
    }
    if any(profile.flaky for profile in profiles) or len(runs) == 1:
        return "low"
    if len(runs) >= 3 and profiles and all(
        profile.confidence == "high" for profile in profiles
    ):
        return "high"
    return "medium"


def _risk_level(penalty: float) -> str:
    if penalty <= 0:
        return "low"
    if penalty <= 10:
        return "medium"
    return "high"


def _verdict(
    pass_rate: float,
    mean_score: float,
    risk_level: str,
    critical_frequency: float,
) -> str:
    if pass_rate < 0.6 or critical_frequency >= 0.2:
        return "blocked"
    if pass_rate >= 0.8 and mean_score >= 80 and risk_level in {"low", "medium"}:
        return "trusted"
    return "needs_review"


def _recommend(tag: str, profiles: tuple[TrustProfile, ...]) -> TagRecommendation:
    candidates = tuple(profile for profile in profiles if profile.verdict != "blocked")
    if not candidates:
        return TagRecommendation(tag=tag, agent_name=None, verdict="blocked")
    ordered = sorted(
        candidates,
        key=lambda item: (
            0 if item.verdict == "trusted" else 1,
            -item.pass_rate,
            -item.mean_score,
            item.average_risk_penalty,
            item.agent_name,
        ),
    )
    winner = ordered[0]
    return TagRecommendation(
        tag=tag,
        agent_name=winner.agent_name,
        verdict=winner.verdict,
    )
