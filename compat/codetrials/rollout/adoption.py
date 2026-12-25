"""Adoption analysis.

Measures AI-agent adoption using aggregate team/repo/agent/task buckets. No individual-engineer
ranking: every metric is a bucket over aggregate evidence. Honestly reports no/low/growing/high
adoption.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.rollout.common import (
    count_bucket,
    group_by_category,
    group_by_team,
    make_id,
    sum_runs,
)
from codetrials.rollout.evidence import CollectedEvidence, EvidenceRow


def _bucketed(mapping: dict[str, int]) -> dict[str, str]:
    return {key: count_bucket(value) for key, value in sorted(mapping.items())}


@dataclass(frozen=True, slots=True)
class AdoptionAnalysis:
    adoption_id: str
    schema_version: str
    time_window: str
    first_use_bucket: str
    active_use_bucket: str
    agent_usage_by_team_bucket: dict[str, str]
    agent_usage_by_repo_bucket: dict[str, str]
    agent_usage_by_task_category: dict[str, str]
    agent_usage_by_time_bucket: dict[str, str]
    new_adopters_bucket: str
    power_user_bucket: str
    inactive_or_abandoned_bucket: str
    adoption_stage: str
    confidence: str
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "adoption_id": self.adoption_id,
            "schema_version": self.schema_version,
            "time_window": self.time_window,
            "first_use_bucket": self.first_use_bucket,
            "active_use_bucket": self.active_use_bucket,
            "agent_usage_by_team_bucket": self.agent_usage_by_team_bucket,
            "agent_usage_by_repo_bucket": self.agent_usage_by_repo_bucket,
            "agent_usage_by_task_category": self.agent_usage_by_task_category,
            "agent_usage_by_time_bucket": self.agent_usage_by_time_bucket,
            "new_adopters_bucket": self.new_adopters_bucket,
            "power_user_bucket": self.power_user_bucket,
            "inactive_or_abandoned_bucket": self.inactive_or_abandoned_bucket,
            "adoption_stage": self.adoption_stage,
            "confidence": self.confidence,
            "limitations": list(self.limitations),
        }


def _repo_runs(rows: list[EvidenceRow]) -> dict[str, int]:
    out: dict[str, int] = {}
    for row in rows:
        out[row.repo_bucket] = out.get(row.repo_bucket, 0) + row.run_count
    return out


def _stage(total_runs: int, active_runs: int, new_runs: int) -> str:
    if total_runs <= 0:
        return "no_adoption"
    if total_runs < 8:
        return "low_adoption"
    if new_runs > active_runs:
        return "growing_adoption"
    if active_runs >= total_runs * 0.5 and total_runs >= 20:
        return "high_adoption"
    return "growing_adoption"


def analyze_adoption(evidence: CollectedEvidence) -> AdoptionAnalysis:
    rows = list(evidence.rows)
    total_runs = sum_runs(rows)
    new_runs = sum(r.run_count for r in rows if r.first_use_period == "recent")
    active_runs = sum(r.run_count for r in rows if r.repeat_use)
    power_users = sum(1 for r in rows if r.run_count >= 10)
    inactive = sum(1 for r in rows
                   if r.run_count and not r.repeat_use and r.first_use_period == "recent")

    team_runs = {team: sum_runs(group)
                 for team, group in group_by_team(rows).items()}
    category_runs = {cat: sum_runs(group)
                     for cat, group in group_by_category(rows).items()}

    return AdoptionAnalysis(
        adoption_id=make_id("ctadopt", [r.to_dict() for r in rows]),
        schema_version="1.0",
        time_window=evidence.time_window,
        first_use_bucket=count_bucket(new_runs),
        active_use_bucket=count_bucket(active_runs),
        agent_usage_by_team_bucket=_bucketed(team_runs),
        agent_usage_by_repo_bucket=_bucketed(_repo_runs(rows)),
        agent_usage_by_task_category=_bucketed(category_runs),
        agent_usage_by_time_bucket={
            "prior": count_bucket(total_runs - new_runs),
            "recent": count_bucket(new_runs),
        },
        new_adopters_bucket=count_bucket(new_runs),
        power_user_bucket=count_bucket(power_users, low=1, high=3),
        inactive_or_abandoned_bucket=count_bucket(inactive, low=1, high=3),
        adoption_stage=_stage(total_runs, active_runs, new_runs),
        confidence=evidence.confidence,
        limitations=(
            "Adoption is measured in aggregate buckets over teams/repos/agents/categories.",
            "No individual engineer is ranked or identified.",
        ),
    )


def explain_adoption(analysis: AdoptionAnalysis) -> str:
    return (
        f"Adoption {analysis.adoption_id}: stage {analysis.adoption_stage}. First-use "
        f"{analysis.first_use_bucket}, active-use {analysis.active_use_bucket}, power users "
        f"{analysis.power_user_bucket}, inactive {analysis.inactive_or_abandoned_bucket}. "
        f"Confidence {analysis.confidence}."
    )


def adoption_from_dict(raw: dict[str, object]) -> AdoptionAnalysis:
    def _sd(key: str) -> dict[str, str]:
        value = raw.get(key, {})
        return {str(k): str(v) for k, v in cast("dict[str, object]", value).items()} \
            if isinstance(value, dict) else {}

    return AdoptionAnalysis(
        adoption_id=str(raw.get("adoption_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        time_window=str(raw.get("time_window", "90d")),
        first_use_bucket=str(raw.get("first_use_bucket", "none")),
        active_use_bucket=str(raw.get("active_use_bucket", "none")),
        agent_usage_by_team_bucket=_sd("agent_usage_by_team_bucket"),
        agent_usage_by_repo_bucket=_sd("agent_usage_by_repo_bucket"),
        agent_usage_by_task_category=_sd("agent_usage_by_task_category"),
        agent_usage_by_time_bucket=_sd("agent_usage_by_time_bucket"),
        new_adopters_bucket=str(raw.get("new_adopters_bucket", "none")),
        power_user_bucket=str(raw.get("power_user_bucket", "none")),
        inactive_or_abandoned_bucket=str(raw.get("inactive_or_abandoned_bucket", "none")),
        adoption_stage=str(raw.get("adoption_stage", "no_adoption")),
        confidence=str(raw.get("confidence", "low")),
        limitations=tuple(str(x) for x in cast("list[object]", raw.get("limitations", []))),
    )


def adoption_report_html(analysis: AdoptionAnalysis) -> str:
    import html

    def table(mapping: dict[str, str]) -> str:
        rows = "".join(
            f"<tr><td>{html.escape(k)}</td><td>{html.escape(v)}</td></tr>"
            for k, v in mapping.items()
        ) or "<tr><td colspan='2'>none</td></tr>"
        return ("<table border='1' cellpadding='6'>"
                f"<tr><th>Bucket</th><th>Usage</th></tr>{rows}</table>")

    limits = "".join(f"<li>{html.escape(x)}</li>" for x in analysis.limitations)
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Adoption</title></head><body>"
        "<h1>AI-agent adoption</h1>"
        f"<p>Stage: <strong>{html.escape(analysis.adoption_stage)}</strong> · Confidence: "
        f"<strong>{html.escape(analysis.confidence)}</strong></p>"
        f"<h2>By team</h2>{table(analysis.agent_usage_by_team_bucket)}"
        f"<h2>By task category</h2>{table(analysis.agent_usage_by_task_category)}"
        f"<h2>Limitations</h2><ul>{limits}</ul>"
        "<p><em>Aggregate buckets only. No individual engineer is ranked.</em></p>"
        "</body></html>\n"
    )
