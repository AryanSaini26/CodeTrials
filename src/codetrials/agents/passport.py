"""Agent passports and trust-aware routing recommendations."""

from __future__ import annotations

import json
import statistics
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from codetrials.analysis import TrustProfile, analyze_trust
from codetrials.db import RunRepository

TrustLevel = Literal["trusted", "needs_review", "blocked"]


class AgentPassport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1"
    identity: str
    version: str = "unknown"
    capabilities: list[str] = Field(default_factory=lambda: list[str]())
    trust_profile: TrustLevel = "needs_review"
    cost_per_minute_usd: float | None = None
    notes: str | None = None

    @field_validator("identity", "version")
    @classmethod
    def value_is_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("agent passport fields must not be blank")
        return value


@dataclass(frozen=True, slots=True)
class RoutingRecommendation:
    task_tag: str
    agent_name: str
    verdict: str
    score: float
    reason: str


def create_passport(
    *,
    identity: str,
    version: str = "unknown",
    capabilities: tuple[str, ...] = (),
    trust_profile: TrustLevel = "needs_review",
    cost_per_minute_usd: float | None = None,
    notes: str | None = None,
) -> AgentPassport:
    return AgentPassport(
        identity=identity,
        version=version,
        capabilities=list(capabilities),
        trust_profile=trust_profile,
        cost_per_minute_usd=cost_per_minute_usd,
        notes=notes,
    )


def load_passport(path: Path) -> AgentPassport:
    return AgentPassport.model_validate_json(path.read_text(encoding="utf-8"))


def write_passport(passport: AgentPassport, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(passport.model_dump_json(indent=2) + "\n", encoding="utf-8")


def explain_passport(passport: AgentPassport) -> tuple[str, ...]:
    lines = [
        f"Identity: {passport.identity}",
        f"Version: {passport.version}",
        f"Trust profile: {passport.trust_profile}",
        "Capabilities: " + (", ".join(passport.capabilities) or "none declared"),
    ]
    if passport.cost_per_minute_usd is not None:
        lines.append(f"Cost/minute: ${passport.cost_per_minute_usd:.4f}")
    if passport.notes:
        lines.append(f"Notes: {passport.notes}")
    return tuple(lines)


def verify_passport(passport: AgentPassport) -> tuple[str, ...]:
    problems: list[str] = []
    if passport.schema_version != "1":
        problems.append(f"unsupported schema_version: {passport.schema_version}")
    if not passport.capabilities:
        problems.append("at least one capability should be declared")
    if passport.cost_per_minute_usd is not None and passport.cost_per_minute_usd < 0:
        problems.append("cost_per_minute_usd must be non-negative")
    return tuple(problems)


def route_agents(
    history: RunRepository,
    suite_run_id: str,
    *,
    task_tag: str | None = None,
    max_cost_per_minute_usd: float | None = None,
) -> tuple[RoutingRecommendation, ...]:
    trust = analyze_trust(history, suite_run_id)
    profiles = tuple(
        profile
        for profile in trust.profiles
        if task_tag is None or profile.tag == task_tag
    )
    if not profiles:
        raise ValueError("no trust profiles match the routing filters")
    recommendations: list[RoutingRecommendation] = []
    for tag in sorted({profile.tag for profile in profiles}):
        candidates = tuple(profile for profile in profiles if profile.tag == tag)
        eligible = tuple(
            profile
            for profile in candidates
            if max_cost_per_minute_usd is None
            or profile.known_cost_usd is None
            or _average_cost(profile) <= max_cost_per_minute_usd
        )
        winner = _ranked(eligible or candidates)[0]
        recommendations.append(
            RoutingRecommendation(
                task_tag=tag,
                agent_name=winner.agent_name,
                verdict=winner.verdict,
                score=_routing_score(winner),
                reason=_routing_reason(winner),
            )
        )
    return tuple(recommendations)


def routing_report_json(recommendations: tuple[RoutingRecommendation, ...]) -> str:
    payload = [asdict(recommendation) for recommendation in recommendations]
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def _ranked(profiles: tuple[TrustProfile, ...]) -> tuple[TrustProfile, ...]:
    return tuple(
        sorted(
            profiles,
            key=lambda profile: (
                _verdict_rank(profile.verdict),
                -profile.pass_rate,
                -profile.trust_score,
                profile.average_risk_penalty,
                _average_cost(profile),
                profile.agent_name,
            ),
        )
    )


def _routing_score(profile: TrustProfile) -> float:
    cost_penalty = 0.0 if profile.known_cost_usd is None else min(15.0, _average_cost(profile))
    score = profile.trust_score - profile.average_risk_penalty * 2.0 - cost_penalty
    return round(max(0.0, score), 2)


def _routing_reason(profile: TrustProfile) -> str:
    cost = (
        "unknown cost"
        if profile.known_cost_usd is None
        else f"${_average_cost(profile):.4f}/run"
    )
    return (
        f"{profile.verdict}; pass rate {profile.pass_rate:.0%}; "
        f"trust {profile.trust_score:.1f}; risk {profile.risk_level}; {cost}"
    )


def _average_cost(profile: TrustProfile) -> float:
    costs = profile.known_cost_usd
    return 999_999.0 if costs is None else statistics.fmean((costs / profile.attempts,))


def _verdict_rank(verdict: str) -> int:
    if verdict == "trusted":
        return 0
    if verdict == "needs_review":
        return 1
    return 2
