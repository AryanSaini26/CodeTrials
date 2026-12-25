"""Cost and budget analysis.

Analyzes AI-agent cost using buckets and clearly-labeled estimates. Unknown cost is represented
honestly (never guessed). Budget checks compare an aggregate cost bucket to a configured monthly
limit bucket and emit the ``BUDGET_THRESHOLD_EXCEEDED`` reason code when exceeded.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.rollout.common import (
    group_by_agent,
    group_by_category,
    group_by_team,
    make_id,
    sum_runs,
)
from codetrials.rollout.evidence import CollectedEvidence, EvidenceRow

_COST_RANK: dict[str, int] = {"low": 1, "medium": 2, "high": 3}
_RANK_COST = {1: "low", 2: "medium", 3: "high"}
_BUDGET_ORDER: dict[str, int] = {"low": 1, "medium": 2, "high": 3}


def dominant_cost_bucket(rows: list[EvidenceRow]) -> str:
    weighted = 0
    weight = 0
    for row in rows:
        rank = _COST_RANK.get(row.cost_bucket)
        if rank is None:
            continue
        weighted += rank * max(row.run_count, 1)
        weight += max(row.run_count, 1)
    if weight == 0:
        return "unknown"
    avg = round(weighted / weight)
    return _RANK_COST.get(max(1, min(3, avg)), "medium")


def _bucketed_costs(groups: dict[str, list[EvidenceRow]]) -> dict[str, str]:
    return {key: dominant_cost_bucket(group) for key, group in sorted(groups.items())}


@dataclass(frozen=True, slots=True)
class CostAnalysis:
    cost_id: str
    schema_version: str
    time_window: str
    is_estimate: bool
    agent_cost_bucket: dict[str, str]
    team_cost_bucket: dict[str, str]
    repo_cost_bucket: dict[str, str]
    task_category_cost_bucket: dict[str, str]
    attempt_cost_bucket: str
    successful_task_cost_bucket: str
    failed_task_cost_bucket: str
    review_cost_proxy_bucket: str
    intervention_cost_bucket: str
    unknown_cost_bucket: str
    overall_cost_bucket: str
    confidence: str
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "cost_id": self.cost_id,
            "schema_version": self.schema_version,
            "time_window": self.time_window,
            "is_estimate": self.is_estimate,
            "agent_cost_bucket": self.agent_cost_bucket,
            "team_cost_bucket": self.team_cost_bucket,
            "repo_cost_bucket": self.repo_cost_bucket,
            "task_category_cost_bucket": self.task_category_cost_bucket,
            "attempt_cost_bucket": self.attempt_cost_bucket,
            "successful_task_cost_bucket": self.successful_task_cost_bucket,
            "failed_task_cost_bucket": self.failed_task_cost_bucket,
            "review_cost_proxy_bucket": self.review_cost_proxy_bucket,
            "intervention_cost_bucket": self.intervention_cost_bucket,
            "unknown_cost_bucket": self.unknown_cost_bucket,
            "overall_cost_bucket": self.overall_cost_bucket,
            "confidence": self.confidence,
            "limitations": list(self.limitations),
        }


def _repo_groups(rows: list[EvidenceRow]) -> dict[str, list[EvidenceRow]]:
    out: dict[str, list[EvidenceRow]] = {}
    for row in rows:
        out.setdefault(row.repo_bucket, []).append(row)
    return out


def analyze_cost(evidence: CollectedEvidence) -> CostAnalysis:
    rows = list(evidence.rows)
    unknown_runs = sum(r.run_count for r in rows if r.cost_bucket == "unknown")
    total_runs = sum_runs(rows)
    interventions = sum(sum(r.intervention_counts.values()) for r in rows)
    review_high = sum(r.run_count for r in rows if r.review_burden_bucket == "high")

    return CostAnalysis(
        cost_id=make_id("ctcost", [r.to_dict() for r in rows]),
        schema_version="1.0",
        time_window=evidence.time_window,
        is_estimate=True,
        agent_cost_bucket=_bucketed_costs(group_by_agent(rows)),
        team_cost_bucket=_bucketed_costs(group_by_team(rows)),
        repo_cost_bucket=_bucketed_costs(_repo_groups(rows)),
        task_category_cost_bucket=_bucketed_costs(group_by_category(rows)),
        attempt_cost_bucket=dominant_cost_bucket(rows),
        successful_task_cost_bucket=dominant_cost_bucket([r for r in rows if r.success_count]),
        failed_task_cost_bucket=dominant_cost_bucket([r for r in rows if r.failure_count]),
        review_cost_proxy_bucket=("high" if review_high >= 8 else
                                  "medium" if review_high >= 3 else "low"),
        intervention_cost_bucket=("high" if interventions >= 8 else
                                  "medium" if interventions >= 3 else
                                  "low" if interventions else "none"),
        unknown_cost_bucket=("high" if total_runs and unknown_runs / total_runs >= 0.35 else
                             "medium" if unknown_runs else "low"),
        overall_cost_bucket=dominant_cost_bucket(rows),
        confidence=evidence.confidence,
        limitations=(
            "All cost figures are bucketed estimates derived from local evidence, not billed "
            "spend.",
            "Unknown cost is reported honestly and never guessed.",
        ),
    )


@dataclass(frozen=True, slots=True)
class BudgetCheck:
    budget_id: str
    monthly_limit_bucket: str
    observed_cost_bucket: str
    exceeded: bool
    decision: str
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "budget_id": self.budget_id,
            "monthly_limit_bucket": self.monthly_limit_bucket,
            "observed_cost_bucket": self.observed_cost_bucket,
            "exceeded": self.exceeded,
            "decision": self.decision,
            "reason_codes": list(self.reason_codes),
        }


def check_budget(cost: CostAnalysis, *, monthly_limit_bucket: str = "medium") -> BudgetCheck:
    observed = cost.overall_cost_bucket
    observed_rank = _BUDGET_ORDER.get(observed, 0)
    limit_rank = _BUDGET_ORDER.get(monthly_limit_bucket, 2)
    exceeded = observed_rank > limit_rank
    reason_codes = ("BUDGET_THRESHOLD_EXCEEDED",) if exceeded else ()
    decision = "require_budget_approval" if exceeded else "expand_agent"
    return BudgetCheck(
        budget_id=make_id("ctbudget", [observed, monthly_limit_bucket]),
        monthly_limit_bucket=monthly_limit_bucket,
        observed_cost_bucket=observed,
        exceeded=exceeded,
        decision=decision,
        reason_codes=reason_codes,
    )


def explain_cost(cost: CostAnalysis) -> str:
    return (
        f"Cost {cost.cost_id} (estimate): overall {cost.overall_cost_bucket}, unknown "
        f"{cost.unknown_cost_bucket}, review-proxy {cost.review_cost_proxy_bucket}, "
        f"interventions {cost.intervention_cost_bucket}. Confidence {cost.confidence}."
    )


def cost_from_dict(raw: dict[str, object]) -> CostAnalysis:
    def _sd(key: str) -> dict[str, str]:
        value = raw.get(key, {})
        return {str(k): str(v) for k, v in cast("dict[str, object]", value).items()} \
            if isinstance(value, dict) else {}

    return CostAnalysis(
        cost_id=str(raw.get("cost_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        time_window=str(raw.get("time_window", "90d")),
        is_estimate=bool(raw.get("is_estimate", True)),
        agent_cost_bucket=_sd("agent_cost_bucket"),
        team_cost_bucket=_sd("team_cost_bucket"),
        repo_cost_bucket=_sd("repo_cost_bucket"),
        task_category_cost_bucket=_sd("task_category_cost_bucket"),
        attempt_cost_bucket=str(raw.get("attempt_cost_bucket", "unknown")),
        successful_task_cost_bucket=str(raw.get("successful_task_cost_bucket", "unknown")),
        failed_task_cost_bucket=str(raw.get("failed_task_cost_bucket", "unknown")),
        review_cost_proxy_bucket=str(raw.get("review_cost_proxy_bucket", "low")),
        intervention_cost_bucket=str(raw.get("intervention_cost_bucket", "none")),
        unknown_cost_bucket=str(raw.get("unknown_cost_bucket", "low")),
        overall_cost_bucket=str(raw.get("overall_cost_bucket", "unknown")),
        confidence=str(raw.get("confidence", "low")),
        limitations=tuple(str(x) for x in cast("list[object]", raw.get("limitations", []))),
    )


def cost_report_html(cost: CostAnalysis) -> str:
    import html

    rows = "".join(
        f"<tr><td>{html.escape(k)}</td><td>{html.escape(v)}</td></tr>"
        for k, v in cost.agent_cost_bucket.items()
    ) or "<tr><td colspan='2'>none</td></tr>"
    limits = "".join(f"<li>{html.escape(x)}</li>" for x in cost.limitations)
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Cost</title></head><body>"
        "<h1>AI-agent cost (estimate)</h1>"
        f"<p>Overall: <strong>{html.escape(cost.overall_cost_bucket)}</strong> · Unknown: "
        f"<strong>{html.escape(cost.unknown_cost_bucket)}</strong></p>"
        "<h2>By agent</h2><table border='1' cellpadding='6'><tr><th>Agent</th>"
        f"<th>Cost bucket</th></tr>{rows}</table>"
        f"<h2>Limitations</h2><ul>{limits}</ul>"
        "<p><em>Bucketed estimates from local evidence — not billed spend.</em></p>"
        "</body></html>\n"
    )
