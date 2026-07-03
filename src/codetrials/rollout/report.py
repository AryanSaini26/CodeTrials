"""Executive rollout report.

Renders the report a VP Engineering / platform lead / CTO would actually read: executive summary,
census, adoption/retention, cost/budget, value proxies, review burden, risk, policy compliance,
governance gaps, portfolio recommendation, delegation matrix, simulation, next-30-days,
limitations, and proof verification. Buckets and estimates only; no individual-engineer ranking.
"""

from __future__ import annotations

import html
from typing import cast

from codetrials.rollout.pipeline import RolloutArtifacts
from codetrials.rollout.proof import RolloutProof, verify_rollout_proof

REPORT_SECTIONS: tuple[str, ...] = (
    "executive_summary",
    "agent_activity_census",
    "adoption_and_retention",
    "cost_and_budget",
    "value_proxies",
    "review_burden",
    "risk_analysis",
    "policy_compliance",
    "governance_gaps",
    "agent_portfolio_recommendation",
    "safe_delegation_matrix",
    "rollout_simulation",
    "recommended_next_30_days",
    "limitations",
    "proof_verification",
)

_LIMITATIONS = (
    "Every metric is a bucket or a labeled proxy; this is not an exact productivity or ROI "
    "measurement.",
    "No individual engineer is ranked or identified; all views are aggregate.",
    "Recommendations are local and evidence-bounded; no agent is claimed best globally.",
    "Fixture and synthetic data are used for demos; production metrics are not fabricated.",
)


def _proof_status(proof: RolloutProof | None) -> str:
    if proof is None:
        return "no proof generated"
    return "VALID" if verify_rollout_proof(proof) else "INVALID"


def _next_steps(artifacts: RolloutArtifacts) -> list[str]:
    steps: list[str] = []
    recs = cast("list[dict[str, object]]",
                artifacts.recommendations.get("recommendations", []))
    ordered = ["require_human_review", "require_strict_guardrails", "require_budget_approval",
               "require_shadow_mode", "add_policy_rule", "restrict_access", "increase_monitoring",
               "expand_access", "collect_more_evidence"]
    seen: set[str] = set()
    for category in ordered:
        for rec in recs:
            if str(rec.get("category")) == category and category not in seen:
                seen.add(category)
                steps.append(f"{category.replace('_', ' ').capitalize()} for "
                             f"{rec.get('agent_category')}/{rec.get('task_category')}.")
    return steps[:6] or ["Collect more rollout evidence over the next 30 days."]


def _executive_summary(artifacts: RolloutArtifacts, proof: RolloutProof | None) -> str:
    adoption_stage = artifacts.adoption.get("adoption_stage", "n/a")
    overall_risk = artifacts.risk.get("overall_risk_bucket", "n/a")
    overall_value = artifacts.value.get("overall_value_bucket", "n/a")
    overall_cost = artifacts.cost.get("overall_cost_bucket", "n/a")
    n_recs = len(cast("list[object]", artifacts.recommendations.get("recommendations", [])))
    return (
        f"AI-agent adoption is at the '{adoption_stage}' stage. Aggregate value proxy is "
        f"{overall_value}, estimated cost is {overall_cost}, and rollout risk is {overall_risk}. "
        f"CodeTrials produced {n_recs} rollout recommendations. Proof: {_proof_status(proof)}."
    )


def build_executive_summary_markdown(
    artifacts: RolloutArtifacts, proof: RolloutProof | None = None
) -> str:
    lines = ["# CodeTrials AgentOps rollout — executive summary", "",
             _executive_summary(artifacts, proof), "", "## Recommended next 30 days", ""]
    lines += [f"{i}. {step}" for i, step in enumerate(_next_steps(artifacts), start=1)]
    lines += ["", "## Limitations", ""]
    lines += [f"- {item}" for item in _LIMITATIONS]
    lines += ["", f"Proof verification: **{_proof_status(proof)}**.", "",
              "Public-safe summary generated from local, aggregate evidence."]
    return "\n".join(lines) + "\n"


def build_report_markdown(
    artifacts: RolloutArtifacts, proof: RolloutProof | None = None
) -> str:
    census = artifacts.census
    adoption = artifacts.adoption
    retention = artifacts.retention
    risk = artifacts.risk
    lines = ["# CodeTrials AgentOps rollout report", "", "## Executive summary", "",
             _executive_summary(artifacts, proof), "",
             "## Agent activity census", "",
             f"- Agents active: {census.get('agents_active_count_bucket')}",
             f"- Repos with activity: {census.get('repos_with_agent_activity_bucket')}",
             f"- Unknown activity: {census.get('unknown_activity_bucket')}",
             "", "## Adoption and retention", "",
             f"- Adoption stage: {adoption.get('adoption_stage')}",
             f"- Retention cohort: {retention.get('overall_cohort')}",
             "", "## Cost and budget", "",
             f"- Overall cost (estimate): {artifacts.cost.get('overall_cost_bucket')}",
             f"- Budget exceeded: {artifacts.budget.get('exceeded')}",
             "", "## Value proxies", "",
             f"- Overall value: {artifacts.value.get('overall_value_bucket')}",
             f"- Safe delegation rate: {artifacts.value.get('safe_delegation_rate')}",
             "", "## Review burden", "",
             f"- Overall burden: {artifacts.review_burden.get('overall_burden_bucket')}",
             "", "## Risk analysis", "",
             f"- Overall risk: {risk.get('overall_risk_bucket')}",
             f"- Sensitive-task risk: {risk.get('sensitive_task_risk_bucket')}",
             f"- Incident-linked risk: {risk.get('incident_linked_risk_bucket')}",
             "", "## Policy compliance", "",
             f"- Status: {artifacts.policy_compliance.get('status')}",
             "", "## Governance gaps", "",
             f"- Gap count: {artifacts.governance_gaps.get('gap_count_bucket')}",
             "", "## Agent portfolio recommendation", ""]
    for rec in cast("list[dict[str, object]]", artifacts.portfolio.get("recommendations", [])):
        lines.append(f"- {rec.get('agent_category')}/{rec.get('task_category')}: "
                     f"{rec.get('decision')} ({rec.get('confidence')})")
    lines += ["", "## Rollout simulation", "",
              f"- {artifacts.simulation.get('action')} → risk "
              f"{artifacts.simulation.get('expected_risk_bucket')}, cost "
              f"{artifacts.simulation.get('expected_cost_bucket')}",
              "", "## Recommended next 30 days", ""]
    lines += [f"{i}. {step}" for i, step in enumerate(_next_steps(artifacts), start=1)]
    lines += ["", "## Limitations", ""]
    lines += [f"- {item}" for item in _LIMITATIONS]
    lines += ["", "## Proof verification", "", f"- Status: {_proof_status(proof)}",
              f"- Proof id: {proof.proof_id if proof else 'n/a'}", "",
              "Public-safe report generated from local, aggregate evidence. No production data."]
    return "\n".join(lines) + "\n"


def build_report_html(artifacts: RolloutArtifacts, proof: RolloutProof | None = None) -> str:
    def esc(value: object) -> str:
        return html.escape(str(value))

    portfolio_rows = "".join(
        f"<tr><td>{esc(r.get('agent_category'))}</td><td>{esc(r.get('task_category'))}</td>"
        f"<td>{esc(r.get('decision'))}</td><td>{esc(r.get('confidence'))}</td></tr>"
        for r in cast("list[dict[str, object]]", artifacts.portfolio.get("recommendations", []))
    ) or "<tr><td colspan='4'>No recommendations</td></tr>"
    steps = "".join(f"<li>{esc(step)}</li>" for step in _next_steps(artifacts))
    limits = "".join(f"<li>{esc(item)}</li>" for item in _LIMITATIONS)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials AgentOps rollout report</title></head><body>"
        "<h1>CodeTrials AgentOps rollout report</h1>"
        f"<h2>Executive summary</h2><p>{esc(_executive_summary(artifacts, proof))}</p>"
        "<h2>Adoption &amp; risk</h2><ul>"
        f"<li>Adoption stage: {esc(artifacts.adoption.get('adoption_stage'))}</li>"
        f"<li>Retention cohort: {esc(artifacts.retention.get('overall_cohort'))}</li>"
        f"<li>Overall risk: {esc(artifacts.risk.get('overall_risk_bucket'))}</li>"
        f"<li>Overall cost (estimate): {esc(artifacts.cost.get('overall_cost_bucket'))}</li>"
        f"<li>Overall value proxy: {esc(artifacts.value.get('overall_value_bucket'))}</li></ul>"
        "<h2>Agent portfolio recommendation</h2>"
        "<table border='1' cellpadding='6'><tr><th>Agent</th><th>Category</th><th>Decision</th>"
        f"<th>Confidence</th></tr>{portfolio_rows}</table>"
        f"<h2>Recommended next 30 days</h2><ol>{steps}</ol>"
        f"<h2>Limitations</h2><ul>{limits}</ul>"
        f"<h2>Proof verification</h2><p>Status: <strong>{esc(_proof_status(proof))}</strong></p>"
        "<p><em>Public-safe report from local, aggregate evidence. No individual is ranked.</em>"
        "</p></body></html>\n"
    )
