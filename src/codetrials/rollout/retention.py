"""Retention analysis.

Determines whether AI-agent usage is retained or novelty-only, using aggregate cohorts and buckets.
No individual-developer ranking. Honestly reports retained / abandoned / one-time / insufficient
evidence cohorts.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.rollout.common import (
    count_bucket,
    group_by_agent,
    group_by_category,
    make_id,
    rate_bucket,
    sum_runs,
)
from codetrials.rollout.evidence import CollectedEvidence, EvidenceRow


def _cohort(rows: list[EvidenceRow]) -> str:
    total = sum_runs(rows)
    if total <= 0:
        return "insufficient_evidence"
    repeat = sum(r.run_count for r in rows if r.repeat_use)
    if total < 4:
        return "insufficient_evidence"
    ratio = repeat / total
    if ratio >= 0.6:
        return "retained"
    if ratio <= 0.2:
        return "abandoned"
    return "one_time"


@dataclass(frozen=True, slots=True)
class RetentionAnalysis:
    retention_id: str
    schema_version: str
    time_window: str
    new_user_cohort_bucket: str
    repeat_user_cohort_bucket: str
    retained_team_cohort: dict[str, str]
    abandoned_team_cohort: dict[str, str]
    agent_retention_by_category: dict[str, str]
    task_category_retention: dict[str, str]
    overall_cohort: str
    confidence: str
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "retention_id": self.retention_id,
            "schema_version": self.schema_version,
            "time_window": self.time_window,
            "new_user_cohort_bucket": self.new_user_cohort_bucket,
            "repeat_user_cohort_bucket": self.repeat_user_cohort_bucket,
            "retained_team_cohort": self.retained_team_cohort,
            "abandoned_team_cohort": self.abandoned_team_cohort,
            "agent_retention_by_category": self.agent_retention_by_category,
            "task_category_retention": self.task_category_retention,
            "overall_cohort": self.overall_cohort,
            "confidence": self.confidence,
            "limitations": list(self.limitations),
        }


def analyze_retention(evidence: CollectedEvidence) -> RetentionAnalysis:
    rows = list(evidence.rows)
    new_runs = sum(r.run_count for r in rows if r.first_use_period == "recent")
    repeat_runs = sum(r.run_count for r in rows if r.repeat_use)

    retained_team: dict[str, str] = {}
    abandoned_team: dict[str, str] = {}
    for team in sorted({r.team_bucket for r in rows}):
        team_rows = [r for r in rows if r.team_bucket == team]
        cohort = _cohort(team_rows)
        if cohort == "retained":
            retained_team[team] = count_bucket(sum_runs(team_rows))
        elif cohort == "abandoned":
            abandoned_team[team] = count_bucket(sum_runs(team_rows))

    agent_retention = {
        agent: rate_bucket(sum(r.run_count for r in group if r.repeat_use), sum_runs(group))
        for agent, group in sorted(group_by_agent(rows).items())
    }
    category_retention = {
        cat: rate_bucket(sum(r.run_count for r in group if r.repeat_use), sum_runs(group))
        for cat, group in sorted(group_by_category(rows).items())
    }

    return RetentionAnalysis(
        retention_id=make_id("ctretain", [r.to_dict() for r in rows]),
        schema_version="1.0",
        time_window=evidence.time_window,
        new_user_cohort_bucket=count_bucket(new_runs),
        repeat_user_cohort_bucket=count_bucket(repeat_runs),
        retained_team_cohort=retained_team,
        abandoned_team_cohort=abandoned_team,
        agent_retention_by_category=agent_retention,
        task_category_retention=category_retention,
        overall_cohort=_cohort(rows),
        confidence=evidence.confidence,
        limitations=(
            "Retention is measured over aggregate team/agent/category cohorts, not individuals.",
            "Short windows and small samples are reported as insufficient evidence.",
        ),
    )


def explain_retention(analysis: RetentionAnalysis) -> str:
    return (
        f"Retention {analysis.retention_id}: overall cohort {analysis.overall_cohort}. "
        f"Repeat-user cohort {analysis.repeat_user_cohort_bucket}; retained teams "
        f"{len(analysis.retained_team_cohort)}, abandoned teams "
        f"{len(analysis.abandoned_team_cohort)}. Confidence {analysis.confidence}."
    )


def retention_from_dict(raw: dict[str, object]) -> RetentionAnalysis:
    def _sd(key: str) -> dict[str, str]:
        value = raw.get(key, {})
        return {str(k): str(v) for k, v in cast("dict[str, object]", value).items()} \
            if isinstance(value, dict) else {}

    return RetentionAnalysis(
        retention_id=str(raw.get("retention_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        time_window=str(raw.get("time_window", "90d")),
        new_user_cohort_bucket=str(raw.get("new_user_cohort_bucket", "none")),
        repeat_user_cohort_bucket=str(raw.get("repeat_user_cohort_bucket", "none")),
        retained_team_cohort=_sd("retained_team_cohort"),
        abandoned_team_cohort=_sd("abandoned_team_cohort"),
        agent_retention_by_category=_sd("agent_retention_by_category"),
        task_category_retention=_sd("task_category_retention"),
        overall_cohort=str(raw.get("overall_cohort", "insufficient_evidence")),
        confidence=str(raw.get("confidence", "low")),
        limitations=tuple(str(x) for x in cast("list[object]", raw.get("limitations", []))),
    )


def retention_report_html(analysis: RetentionAnalysis) -> str:
    import html

    def table(mapping: dict[str, str], header: str) -> str:
        rows = "".join(
            f"<tr><td>{html.escape(k)}</td><td>{html.escape(v)}</td></tr>"
            for k, v in mapping.items()
        ) or "<tr><td colspan='2'>none</td></tr>"
        return ("<table border='1' cellpadding='6'>"
                f"<tr><th>{html.escape(header)}</th><th>Retention</th></tr>{rows}</table>")

    limits = "".join(f"<li>{html.escape(x)}</li>" for x in analysis.limitations)
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Retention</title></head><body>"
        "<h1>AI-agent retention</h1>"
        f"<p>Overall cohort: <strong>{html.escape(analysis.overall_cohort)}</strong> · "
        f"Confidence: <strong>{html.escape(analysis.confidence)}</strong></p>"
        f"<h2>By agent</h2>{table(analysis.agent_retention_by_category, 'Agent')}"
        f"<h2>By task category</h2>{table(analysis.task_category_retention, 'Category')}"
        f"<h2>Limitations</h2><ul>{limits}</ul>"
        "<p><em>Aggregate cohorts only. No individual developer is ranked.</em></p>"
        "</body></html>\n"
    )
