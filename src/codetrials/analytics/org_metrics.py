"""Organization-level adoption metrics computed from local history.

Answers an engineering manager's questions — how many agent evaluations ran, how
many were trusted vs blocked, the policy block rate, security finding rate, and
cost per trusted result — entirely from the local database. No code is uploaded.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

from codetrials.db import RunRepository

# Finding categories that count as security-relevant.
_SECURITY_CATEGORIES: frozenset[str] = frozenset(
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
class AgentAdoption:
    agent_name: str
    evaluations: int
    trusted: int
    blocked: int

    @property
    def trust_rate(self) -> float:
        return self.trusted / self.evaluations if self.evaluations else 0.0


@dataclass(frozen=True, slots=True)
class OrgMetrics:
    suite_runs: int
    evaluations: int
    trusted: int
    blocked: int
    failed: int
    policy_block_rate: float
    hidden_failure_rate: float
    security_finding_rate: float
    total_cost_usd: float
    cost_per_trusted_usd: float | None
    by_agent: tuple[AgentAdoption, ...] = field(default_factory=tuple)


def compute_org_metrics(history: RunRepository, *, limit: int = 500) -> OrgMetrics:
    """Aggregate adoption metrics across recent suite runs."""
    suite_runs = history.list_suite_runs(limit)
    evaluations = 0
    trusted = 0
    blocked = 0
    failed = 0
    hidden_failures = 0
    security_runs = 0
    total_cost = 0.0
    per_agent: dict[str, list[int]] = {}

    for suite in suite_runs:
        for run in history.list_agent_runs(suite.id):
            evaluations += 1
            counts = per_agent.setdefault(run.agent_name, [0, 0, 0])
            counts[0] += 1
            if run.status == "passed":
                trusted += 1
                counts[1] += 1
            elif run.status == "blocked":
                blocked += 1
                counts[2] += 1
            elif run.status == "failed":
                failed += 1
            if run.cost_available and run.estimated_cost_usd is not None:
                total_cost += run.estimated_cost_usd
            categories = {f.category for f in history.list_findings(run.id)}
            if "public_pass_hidden_fail" in categories:
                hidden_failures += 1
            if categories & _SECURITY_CATEGORIES:
                security_runs += 1

    by_agent = tuple(
        AgentAdoption(agent_name=name, evaluations=c[0], trusted=c[1], blocked=c[2])
        for name, c in sorted(per_agent.items())
    )
    return OrgMetrics(
        suite_runs=len(suite_runs),
        evaluations=evaluations,
        trusted=trusted,
        blocked=blocked,
        failed=failed,
        policy_block_rate=_rate(blocked, evaluations),
        hidden_failure_rate=_rate(hidden_failures, evaluations),
        security_finding_rate=_rate(security_runs, evaluations),
        total_cost_usd=round(total_cost, 6),
        cost_per_trusted_usd=round(total_cost / trusted, 6) if trusted and total_cost else None,
        by_agent=by_agent,
    )


def org_metrics_to_dict(metrics: OrgMetrics) -> dict[str, object]:
    return asdict(metrics)


def _rate(part: int, whole: int) -> float:
    return round(part / whole, 4) if whole else 0.0
