"""Rollout recommendation engine.

Synthesizes an actionable rollout plan from the portfolio, risk, cost/budget, policy-compliance, and
governance-gap analyses. Each recommendation carries a category, scope bucket, reason codes, and
evidence hashes. Grouped by team/repo/agent/task-category buckets.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.rollout.common import make_id
from codetrials.rollout.cost import analyze_cost, check_budget
from codetrials.rollout.evidence import CollectedEvidence
from codetrials.rollout.governance import detect_governance_gaps
from codetrials.rollout.policy_compliance import analyze_policy_compliance
from codetrials.rollout.portfolio import recommend_portfolio

_PORTFOLIO_TO_RECOMMENDATION: dict[str, str] = {
    "expand_agent": "expand_access",
    "restrict_agent": "restrict_access",
    "pause_agent_rollout": "require_human_review",
    "keep_agent_limited": "increase_monitoring",
    "needs_more_evidence": "collect_more_evidence",
}
_GAP_ACTION_TO_RECOMMENDATION: dict[str, str] = {
    "add_policy_rule": "add_policy_rule",
    "require_budget_approval": "require_budget_approval",
    "require_strict_guardrails": "require_strict_guardrails",
    "require_shadow_mode": "require_shadow_mode",
    "require_human_review": "require_human_review",
    "increase_monitoring": "increase_monitoring",
    "collect_more_evidence": "collect_more_evidence",
}


@dataclass(frozen=True, slots=True)
class Recommendation:
    category: str
    scope_bucket: str
    agent_category: str
    task_category: str
    reason_codes: tuple[str, ...]
    evidence_hashes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "category": self.category,
            "scope_bucket": self.scope_bucket,
            "agent_category": self.agent_category,
            "task_category": self.task_category,
            "reason_codes": list(self.reason_codes),
            "evidence_hashes": list(self.evidence_hashes),
        }


@dataclass(frozen=True, slots=True)
class RolloutRecommendations:
    recommendations_id: str
    schema_version: str
    recommendations: tuple[Recommendation, ...]
    confidence: str
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "recommendations_id": self.recommendations_id,
            "schema_version": self.schema_version,
            "recommendations": [r.to_dict() for r in self.recommendations],
            "confidence": self.confidence,
            "limitations": list(self.limitations),
        }


def recommend_rollout(evidence: CollectedEvidence) -> RolloutRecommendations:
    portfolio = recommend_portfolio(evidence)
    compliance = analyze_policy_compliance(evidence)
    cost = analyze_cost(evidence)
    budget = check_budget(cost)
    gaps = detect_governance_gaps(evidence)

    recs: list[Recommendation] = []
    seen: set[tuple[str, str, str]] = set()

    def _add(category: str, agent: str, task: str, reason_codes: tuple[str, ...],
             hashes: tuple[str, ...], scope: str = "agent_task") -> None:
        key = (category, agent, task)
        if key in seen:
            return
        seen.add(key)
        recs.append(Recommendation(
            category=category, scope_bucket=scope, agent_category=agent,
            task_category=task, reason_codes=reason_codes, evidence_hashes=hashes))

    for rec in portfolio.recommendations:
        category = _PORTFOLIO_TO_RECOMMENDATION.get(rec.decision, "collect_more_evidence")
        _add(category, rec.agent_category, rec.task_category, rec.reason_codes,
             rec.evidence_hashes)
        if rec.decision == "pause_agent_rollout":
            _add("require_strict_guardrails", rec.agent_category, rec.task_category,
                 rec.reason_codes, rec.evidence_hashes)
        if "AGENT_PORTFOLIO_OVERLAP" in rec.reason_codes:
            _add("change_default_agent", rec.agent_category, rec.task_category,
                 rec.reason_codes, rec.evidence_hashes)

    if compliance.bypass_events:
        _add("add_policy_rule", "all", "all", ("POLICY_BYPASS_DETECTED",),
             (compliance.compliance_id,), scope="org")
    if compliance.missing_guardrail_events:
        for event in compliance.missing_guardrail_events:
            _add("require_strict_guardrails", str(event.get("agent_category", "all")),
                 str(event.get("task_category", "all")),
                 ("SENSITIVE_TASKS_WITHOUT_GUARDRAILS",), (compliance.compliance_id,))

    if budget.exceeded:
        _add("require_budget_approval", "all", "all", budget.reason_codes,
             (budget.budget_id,), scope="org")

    for gap in gaps.gaps:
        category = _GAP_ACTION_TO_RECOMMENDATION.get(gap.recommended_action, "add_policy_rule")
        _add(category, "all", "all", (), (gaps.gaps_id,), scope=gap.affected_scope_bucket)

    if not recs:
        _add("collect_more_evidence", "all", "all", ("INSUFFICIENT_ROLLOUT_EVIDENCE",),
             (evidence.evidence_id,), scope="org")

    return RolloutRecommendations(
        recommendations_id=make_id("ctrec", [r.to_dict() for r in recs]),
        schema_version="1.0",
        recommendations=tuple(recs),
        confidence=evidence.confidence,
        limitations=(
            "Recommendations aggregate portfolio, risk, cost, compliance, and gap evidence.",
            "They are local and evidence-bounded; no agent is claimed best globally.",
        ),
    )


def explain_recommendations(recommendations: RolloutRecommendations) -> str:
    counts: dict[str, int] = {}
    for rec in recommendations.recommendations:
        counts[rec.category] = counts.get(rec.category, 0) + 1
    summary = ", ".join(f"{k}:{v}" for k, v in sorted(counts.items()))
    return (
        f"Recommendations {recommendations.recommendations_id}: "
        f"{len(recommendations.recommendations)} actions — {summary}. Confidence "
        f"{recommendations.confidence}."
    )


def recommendations_from_dict(raw: dict[str, object]) -> RolloutRecommendations:
    recs: list[Recommendation] = []
    for r in cast("list[object]", raw.get("recommendations", [])):
        if not isinstance(r, dict):
            continue
        rd = cast("dict[str, object]", r)
        recs.append(Recommendation(
            category=str(rd.get("category", "")),
            scope_bucket=str(rd.get("scope_bucket", "org")),
            agent_category=str(rd.get("agent_category", "all")),
            task_category=str(rd.get("task_category", "all")),
            reason_codes=tuple(str(x) for x in cast("list[object]", rd.get("reason_codes", []))),
            evidence_hashes=tuple(str(x) for x in cast("list[object]",
                                                       rd.get("evidence_hashes", []))),
        ))
    return RolloutRecommendations(
        recommendations_id=str(raw.get("recommendations_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        recommendations=tuple(recs),
        confidence=str(raw.get("confidence", "low")),
        limitations=tuple(str(x) for x in cast("list[object]", raw.get("limitations", []))),
    )


def recommendations_report_html(recommendations: RolloutRecommendations) -> str:
    import html

    rows = "".join(
        f"<tr><td>{html.escape(r.category)}</td><td>{html.escape(r.scope_bucket)}</td>"
        f"<td>{html.escape(r.agent_category)}</td><td>{html.escape(r.task_category)}</td>"
        f"<td>{html.escape(', '.join(r.reason_codes) or 'none')}</td></tr>"
        for r in recommendations.recommendations
    ) or "<tr><td colspan='5'>No recommendations</td></tr>"
    limits = "".join(f"<li>{html.escape(x)}</li>" for x in recommendations.limitations)
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Recommendations</title>"
        "</head><body><h1>Rollout recommendations</h1>"
        "<table border='1' cellpadding='6'><tr><th>Category</th><th>Scope</th><th>Agent</th>"
        f"<th>Task</th><th>Reason codes</th></tr>{rows}</table>"
        f"<h2>Limitations</h2><ul>{limits}</ul>"
        "<p><em>Local, evidence-bounded recommendations.</em></p>"
        "</body></html>\n"
    )
