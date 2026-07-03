"""Agent activity census.

Builds a privacy-safe, multi-signal census of AI-agent activity from collected evidence: how many
agents are active, how many repos show activity, activity by category, and an honest bucket for
unknown/ambiguous activity. Buckets only — no names, emails, repo names, or raw PR/commit text.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.rollout.common import group_by_category, make_id, sum_runs
from codetrials.rollout.evidence import CollectedEvidence


def _agents_bucket(n: int) -> str:
    if n <= 0:
        return "0"
    if n <= 2:
        return "1-2"
    if n <= 5:
        return "3-5"
    if n <= 10:
        return "6-10"
    return ">10"


def _repos_bucket(n: int) -> str:
    if n <= 0:
        return "0"
    if n <= 5:
        return "1-5"
    if n <= 20:
        return "6-20"
    if n <= 100:
        return "21-100"
    return ">100"


def _unknown_bucket(unknown_runs: int, total_runs: int) -> str:
    if total_runs <= 0:
        return "high"
    ratio = unknown_runs / total_runs
    if ratio < 0.1:
        return "low"
    if ratio < 0.35:
        return "medium"
    return "high"


@dataclass(frozen=True, slots=True)
class AgentCensus:
    census_id: str
    schema_version: str
    time_window: str
    agents_active_count_bucket: str
    repos_with_agent_activity_bucket: str
    agent_activity_by_category: tuple[dict[str, object], ...]
    unknown_activity_bucket: str
    confidence: str
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "census_id": self.census_id,
            "schema_version": self.schema_version,
            "time_window": self.time_window,
            "agents_active_count_bucket": self.agents_active_count_bucket,
            "repos_with_agent_activity_bucket": self.repos_with_agent_activity_bucket,
            "agent_activity_by_category": list(self.agent_activity_by_category),
            "unknown_activity_bucket": self.unknown_activity_bucket,
            "confidence": self.confidence,
            "limitations": list(self.limitations),
        }


def build_census(evidence: CollectedEvidence) -> AgentCensus:
    rows = list(evidence.rows)
    active_agents = {
        r.agent_category for r in rows if r.agent_category != "unknown" and r.run_count}
    repos = {r.repo_bucket for r in rows if r.run_count}
    total_runs = sum_runs(rows)
    unknown_runs = sum(r.run_count for r in rows if r.agent_category == "unknown")

    by_category: list[dict[str, object]] = []
    for category, group in sorted(group_by_category(rows).items()):
        agents = sorted({r.agent_category for r in group if r.run_count})
        runs = sum_runs(group)
        by_category.append({
            "task_category": category,
            "agent_categories": agents,
            "activity_bucket": _repos_bucket(runs) if runs > 5 else (
                "1-5" if runs else "0"),
            "run_count_bucket": "high" if runs >= 10 else ("medium" if runs >= 3 else "low"),
        })

    confidence = evidence.confidence
    limitations = [
        "Census combines routing, monitor, trust, and PR/release/incident signals; agent "
        "attribution is best-effort and some activity may be unknown.",
        "Counts are bucketed; this is not an individual-usage or productivity measurement.",
    ]
    if unknown_runs:
        limitations.append("Some activity could not be attributed to a known agent category.")

    return AgentCensus(
        census_id=make_id("ctcensus", [r.to_dict() for r in rows]),
        schema_version="1.0",
        time_window=evidence.time_window,
        agents_active_count_bucket=_agents_bucket(len(active_agents)),
        repos_with_agent_activity_bucket=_repos_bucket(len(repos)),
        agent_activity_by_category=tuple(by_category),
        unknown_activity_bucket=_unknown_bucket(unknown_runs, total_runs),
        confidence=confidence,
        limitations=tuple(limitations),
    )


def explain_census(census: AgentCensus) -> str:
    return (
        f"Census {census.census_id}: {census.agents_active_count_bucket} agents active across "
        f"{census.repos_with_agent_activity_bucket} repos over {census.time_window}. Unknown "
        f"activity: {census.unknown_activity_bucket}. Confidence: {census.confidence}. "
        f"Categories observed: {len(census.agent_activity_by_category)}."
    )


def census_from_dict(raw: dict[str, object]) -> AgentCensus:
    cats = raw.get("agent_activity_by_category", [])
    return AgentCensus(
        census_id=str(raw.get("census_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        time_window=str(raw.get("time_window", "90d")),
        agents_active_count_bucket=str(raw.get("agents_active_count_bucket", "0")),
        repos_with_agent_activity_bucket=str(raw.get("repos_with_agent_activity_bucket", "0")),
        agent_activity_by_category=tuple(
            cast("dict[str, object]", c) for c in cast("list[object]", cats)
            if isinstance(c, dict)),
        unknown_activity_bucket=str(raw.get("unknown_activity_bucket", "high")),
        confidence=str(raw.get("confidence", "low")),
        limitations=tuple(str(x) for x in cast("list[object]", raw.get("limitations", []))),
    )


def census_report_html(census: AgentCensus) -> str:
    import html

    def _agents(c: dict[str, object]) -> str:
        return ", ".join(str(a) for a in cast("list[object]", c.get("agent_categories", [])))

    rows = "".join(
        f"<tr><td>{html.escape(str(c.get('task_category')))}</td>"
        f"<td>{html.escape(_agents(c))}</td>"
        f"<td>{html.escape(str(c.get('run_count_bucket')))}</td></tr>"
        for c in census.agent_activity_by_category
    ) or "<tr><td colspan='3'>No activity observed</td></tr>"
    limits = "".join(f"<li>{html.escape(x)}</li>" for x in census.limitations)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Agent activity census</title></head><body>"
        "<h1>Agent activity census</h1>"
        f"<p>Agents active: <strong>{html.escape(census.agents_active_count_bucket)}</strong> · "
        f"Repos: <strong>{html.escape(census.repos_with_agent_activity_bucket)}</strong> · "
        f"Unknown activity: <strong>{html.escape(census.unknown_activity_bucket)}</strong> · "
        f"Confidence: <strong>{html.escape(census.confidence)}</strong></p>"
        "<h2>Activity by task category</h2>"
        "<table border='1' cellpadding='6'><tr><th>Category</th><th>Agents</th>"
        f"<th>Runs</th></tr>{rows}</table>"
        f"<h2>Limitations</h2><ul>{limits}</ul>"
        "<p><em>Public-safe census generated from local, aggregate evidence.</em></p>"
        "</body></html>\n"
    )
