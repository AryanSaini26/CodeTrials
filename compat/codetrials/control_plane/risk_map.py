"""Org-wide agent risk map: where agents create risk across repos and categories.

Aggregates discovered agent activity, repo-graph file criticality, and local
evaluation history (security findings, policy blocks, hidden failures) into a
single map. Generated locally; no hosted cloud required.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field

from codetrials.control_plane.inventory import AgentInventoryEntry
from codetrials.db import RunRepository

_SECURITY_CATEGORIES = frozenset(
    {
        "secret_detected",
        "insecure_code",
        "auth_code_change",
        "payment_code_change",
        "infra_change",
        "dangerous_command",
        "ci_workflow_change",
        "public_pass_hidden_fail",
    }
)


@dataclass(frozen=True, slots=True)
class RepoRisk:
    repo: str
    activity_count: int
    risk_score: float


@dataclass(frozen=True, slots=True)
class AgentRisk:
    agent_name: str
    activity_count: int
    blocked: int
    security_findings: int
    risk_score: float


@dataclass(frozen=True, slots=True)
class CategoryRisk:
    category: str
    count: int
    criticality: float


@dataclass(frozen=True, slots=True)
class RiskMap:
    window: str
    repos: tuple[RepoRisk, ...] = field(default_factory=tuple)
    agents: tuple[AgentRisk, ...] = field(default_factory=tuple)
    categories: tuple[CategoryRisk, ...] = field(default_factory=tuple)
    total_findings: int = 0
    total_blocks: int = 0


_CATEGORY_CRITICALITY = {
    "payment_code_change": 1.0,
    "secret_detected": 1.0,
    "auth_code_change": 0.95,
    "infra_change": 0.9,
    "ci_workflow_change": 0.9,
    "dangerous_command": 0.85,
    "public_pass_hidden_fail": 0.85,
    "dependency_change": 0.7,
    "test_weakening": 0.7,
}


def build_risk_map(
    history: RunRepository,
    inventory: list[AgentInventoryEntry],
    *,
    window: str = "30d",
    limit: int = 200,
) -> RiskMap:
    category_counts: dict[str, int] = {}
    total_findings = 0
    total_blocks = 0
    agent_blocks: dict[str, int] = {}
    agent_security: dict[str, int] = {}

    for suite in history.list_suite_runs(limit):
        for run in history.list_agent_runs(suite.id):
            categories = {f.category for f in history.list_findings(run.id)}
            for category in categories:
                category_counts[category] = category_counts.get(category, 0) + 1
                total_findings += 1
            if run.status == "blocked":
                total_blocks += 1
                agent_blocks[run.agent_name] = agent_blocks.get(run.agent_name, 0) + 1
            if categories & _SECURITY_CATEGORIES:
                agent_security[run.agent_name] = agent_security.get(run.agent_name, 0) + 1

    categories = tuple(
        sorted(
            (
                CategoryRisk(
                    category=name,
                    count=count,
                    criticality=_CATEGORY_CRITICALITY.get(name, 0.4),
                )
                for name, count in category_counts.items()
            ),
            key=lambda c: (-c.criticality, -c.count, c.category),
        )
    )

    agents = tuple(
        sorted(
            (
                AgentRisk(
                    agent_name=entry.agent_name,
                    activity_count=entry.activity_count,
                    blocked=agent_blocks.get(entry.agent_name, 0),
                    security_findings=agent_security.get(entry.agent_name, 0),
                    risk_score=round(
                        min(
                            1.0,
                            0.1 * agent_blocks.get(entry.agent_name, 0)
                            + 0.15 * agent_security.get(entry.agent_name, 0)
                            + 0.02 * entry.activity_count,
                        ),
                        4,
                    ),
                )
                for entry in inventory
            ),
            key=lambda a: (-a.risk_score, -a.activity_count, a.agent_name),
        )
    )

    repo_counts: dict[str, int] = {}
    for entry in inventory:
        for repo in entry.repos_seen:
            repo_counts[repo] = repo_counts.get(repo, 0) + entry.activity_count
    repos = tuple(
        sorted(
            (
                RepoRisk(
                    repo=repo,
                    activity_count=count,
                    risk_score=round(min(1.0, 0.05 * count), 4),
                )
                for repo, count in repo_counts.items()
            ),
            key=lambda r: (-r.risk_score, r.repo),
        )
    )

    return RiskMap(
        window=window,
        repos=repos,
        agents=agents,
        categories=categories,
        total_findings=total_findings,
        total_blocks=total_blocks,
    )


def risk_map_payload(risk_map: RiskMap) -> dict[str, object]:
    return {
        "window": risk_map.window,
        "total_findings": risk_map.total_findings,
        "total_blocks": risk_map.total_blocks,
        "repos": [asdict(r) for r in risk_map.repos],
        "agents": [asdict(a) for a in risk_map.agents],
        "categories": [asdict(c) for c in risk_map.categories],
    }


def risk_map_json(risk_map: RiskMap) -> str:
    return json.dumps(risk_map_payload(risk_map), indent=2) + "\n"


def risk_map_csv(risk_map: RiskMap) -> str:
    import csv
    import io

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["kind", "name", "count", "score"])
    for repo in risk_map.repos:
        writer.writerow(["repo", repo.repo, repo.activity_count, repo.risk_score])
    for agent in risk_map.agents:
        writer.writerow(["agent", agent.agent_name, agent.activity_count, agent.risk_score])
    for category in risk_map.categories:
        writer.writerow(["category", category.category, category.count, category.criticality])
    return buffer.getvalue()


def risk_map_markdown(risk_map: RiskMap) -> str:
    lines = [
        f"# Org-wide agent risk map ({risk_map.window})",
        "",
        f"Total findings: {risk_map.total_findings} · Total blocks: {risk_map.total_blocks}",
        "",
        "## Top risky agents",
        "",
        "| Agent | Activities | Blocked | Security findings | Risk |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for agent in risk_map.agents[:10]:
        lines.append(
            f"| {agent.agent_name} | {agent.activity_count} | {agent.blocked} | "
            f"{agent.security_findings} | {agent.risk_score:.2f} |"
        )
    lines += ["", "## Top risky file categories", "",
              "| Category | Count | Criticality |", "| --- | ---: | ---: |"]
    for category in risk_map.categories[:10]:
        lines.append(f"| {category.category} | {category.count} | {category.criticality:.2f} |")
    lines += ["", "## Top repos by agent activity", "",
              "| Repo | Activities | Risk |", "| --- | ---: | ---: |"]
    for repo in risk_map.repos[:10]:
        lines.append(f"| {repo.repo} | {repo.activity_count} | {repo.risk_score:.2f} |")
    if not risk_map.repos:
        lines.append("| (no repo metadata) | 0 | 0.00 |")
    lines.append("")
    return "\n".join(lines) + "\n"
