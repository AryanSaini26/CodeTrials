"""Rollout Intelligence integration.

Contributes rollout insights to the Intelligence Network as *aggregate-only* buckets — never raw
task text, traces, prompts, diffs, logs, repo names, emails, names, or secrets. Every leaf is a
bucket string or a count. Also builds rollout advisories and policy packs from the aggregated
buckets.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

CONTRIBUTION_FIELDS: tuple[str, ...] = (
    "agent_category_bucket",
    "task_category_bucket",
    "adoption_bucket",
    "retention_bucket",
    "cost_bucket",
    "value_proxy_bucket",
    "review_burden_bucket",
    "risk_bucket",
    "policy_compliance_bucket",
    "rollout_decision_bucket",
    "governance_gap_bucket",
    "portfolio_recommendation_bucket",
    "safe_delegation_bucket",
)

_ALLOWED_BUCKET_VALUES: frozenset[str] = frozenset({
    "none", "unknown", "low", "medium", "high", "critical",
    "no_adoption", "low_adoption", "growing_adoption", "high_adoption",
    "retained", "abandoned", "one_time", "insufficient_evidence",
    "compliant", "partially_compliant", "bypassed", "insufficient_policy_evidence",
    "expand_agent", "restrict_agent", "keep_agent_limited", "pause_agent_rollout",
    "needs_more_evidence", "autonomous", "supervised", "shadow_only", "human_required",
})


def rollout_contribution_buckets(repo_root: Path) -> dict[str, object]:
    """Aggregate stored rollout artifacts into public-safe bucket tallies."""
    from codetrials.rollout.store import load_latest

    def _load(name: str) -> dict[str, object]:
        raw = load_latest(repo_root, name)
        return cast("dict[str, object]", raw) if isinstance(raw, dict) else {}

    adoption = _load("adoption.json")
    retention = _load("retention.json")
    cost = _load("cost-analysis.json")
    value = _load("value-proxies.json")
    review = _load("review-burden.json")
    risk = _load("risk-analysis.json")
    compliance = _load("policy-compliance.json")
    gaps = _load("governance-gaps.json")
    portfolio = _load("portfolio-recommendation.json")

    decision_counts: dict[str, int] = {}
    for rec in cast("list[dict[str, object]]", portfolio.get("recommendations", [])):
        decision = str(rec.get("decision", "needs_more_evidence"))
        decision_counts[decision] = decision_counts.get(decision, 0) + 1

    return {
        "adoption_bucket": str(adoption.get("adoption_stage", "no_adoption")),
        "retention_bucket": str(retention.get("overall_cohort", "insufficient_evidence")),
        "cost_bucket": str(cost.get("overall_cost_bucket", "unknown")),
        "value_proxy_bucket": str(value.get("overall_value_bucket", "low")),
        "review_burden_bucket": str(review.get("overall_burden_bucket", "unknown")),
        "risk_bucket": str(risk.get("overall_risk_bucket", "unknown")),
        "policy_compliance_bucket": str(compliance.get("status", "insufficient_policy_evidence")),
        "governance_gap_bucket": str(gaps.get("gap_count_bucket", "none")),
        "rollout_decision_bucket": decision_counts,
    }


def contribution_is_aggregate_only(buckets: dict[str, object]) -> bool:
    """True iff every leaf is an allowed bucket string or a non-negative integer count."""
    for value in buckets.values():
        if isinstance(value, dict):
            for count in cast("dict[str, object]", value).values():
                if not isinstance(count, int) or isinstance(count, bool) or count < 0:
                    return False
        elif isinstance(value, str):
            if value not in _ALLOWED_BUCKET_VALUES:
                return False
        else:
            return False
    return True


def build_rollout_advisories(buckets: dict[str, object]) -> list[dict[str, object]]:
    advisories: list[dict[str, object]] = []
    if str(buckets.get("risk_bucket")) in {"high", "critical"}:
        advisories.append({
            "advisory_id": "rollout-elevated-risk",
            "category": "governance",
            "severity": "high",
            "summary": "Aggregate rollout risk is elevated; require strict guardrails for "
                       "sensitive task categories before expanding autonomy.",
        })
    if str(buckets.get("policy_compliance_bucket")) == "bypassed":
        advisories.append({
            "advisory_id": "rollout-policy-bypass",
            "category": "governance",
            "severity": "critical",
            "summary": "AI-agent usage bypassed required policy gates; enforce AgentOps routing "
                       "policy gating org-wide.",
        })
    if str(buckets.get("cost_bucket")) == "high":
        advisories.append({
            "advisory_id": "rollout-high-cost",
            "category": "finops",
            "severity": "medium",
            "summary": "Estimated agent cost is high; add budget limits and approval actions.",
        })
    return advisories


def rollout_policy_pack(name: str = "rollout-governance") -> dict[str, object]:
    return {
        "pack_id": f"ctpack_rollout_{name}",
        "type": "rollout",
        "name": name,
        "rules": [
            {"when": "risk_bucket in (high, critical)",
             "decision": "require_strict_guardrails"},
            {"when": "policy_compliance_bucket=bypassed", "decision": "pause_agent_rollout"},
            {"when": "cost_bucket=high", "decision": "require_budget_approval"},
            {"when": "adoption_bucket=high_adoption and risk_bucket=low",
             "decision": "expand_agent"},
        ],
        "note": "Aggregate-derived rollout policy pack; buckets and decisions only.",
    }
