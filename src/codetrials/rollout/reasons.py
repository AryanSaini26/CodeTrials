"""Rollout decision states, metric categories, and reason-code registry (v1.9).

Canonical vocabularies for AgentOps Rollout Intelligence: org-level rollout decision states, the
metric categories the analyses report against, and the reason codes emitted by the portfolio
optimizer, governance-gap detector, FinOps evaluator, and recommendation engine. Public-safe: codes
and descriptions only — never source, diffs, prompts, paths, names, or private data.
"""

from __future__ import annotations

from dataclasses import dataclass

# Canonical rollout decision states.
ROLLOUT_DECISIONS: tuple[str, ...] = (
    "expand_agent",
    "restrict_agent",
    "keep_agent_limited",
    "pause_agent_rollout",
    "remove_agent_from_policy",
    "require_shadow_mode",
    "require_human_review",
    "require_strict_guardrails",
    "require_budget_approval",
    "increase_monitoring",
    "needs_more_evidence",
)

# Metric categories the rollout analyses report against.
ROLLOUT_METRIC_CATEGORIES: tuple[str, ...] = (
    "adoption",
    "retention",
    "cost",
    "value_proxy",
    "review_burden",
    "risk",
    "policy_compliance",
    "safe_delegation",
    "incident_linkage",
    "release_outcome",
    "portfolio_fit",
    "governance_gap",
)

# Recommendation categories emitted by the rollout recommendation engine.
RECOMMENDATION_CATEGORIES: tuple[str, ...] = (
    "expand_access",
    "restrict_access",
    "require_shadow_mode",
    "require_human_review",
    "require_budget_approval",
    "require_strict_guardrails",
    "change_default_agent",
    "reduce_attempt_limit",
    "increase_monitoring",
    "add_policy_rule",
    "collect_more_evidence",
)

# Governance gap categories detected by the gap detector.
GOVERNANCE_GAP_CATEGORIES: tuple[str, ...] = (
    "missing_routing_policy",
    "missing_budget_limit",
    "missing_sensitive_task_guardrails",
    "missing_shadow_mode",
    "missing_release_assurance",
    "missing_incident_feedback",
    "missing_human_review_policy",
    "missing_agent_registry",
    "missing_cost_attribution",
    "missing_unknown_agent_detection",
    "missing_policy_update_loop",
)

# Guardrail profiles required for sensitive task categories during rollout.
SENSITIVE_GUARDRAIL_PROFILES: tuple[str, ...] = (
    "human_required",
    "release_assurance_required",
)

# Generic low/medium/high bucket vocabulary shared across analyses.
BUCKETS: tuple[str, ...] = ("low", "medium", "high")
CONFIDENCE_LEVELS: tuple[str, ...] = ("low", "medium", "high")

# Ordering for worst-decision selection (higher = more restrictive / more cautious).
_DECISION_RANK: dict[str, int] = {
    "expand_agent": 0,
    "keep_agent_limited": 1,
    "increase_monitoring": 2,
    "require_shadow_mode": 3,
    "require_budget_approval": 3,
    "needs_more_evidence": 3,
    "require_strict_guardrails": 4,
    "require_human_review": 4,
    "restrict_agent": 5,
    "pause_agent_rollout": 6,
    "remove_agent_from_policy": 6,
}


@dataclass(frozen=True, slots=True)
class RolloutReasonCode:
    code: str
    severity: str
    default_decision: str
    description: str

    def to_dict(self) -> dict[str, object]:
        return {
            "code": self.code,
            "severity": self.severity,
            "default_decision": self.default_decision,
            "description": self.description,
        }


ROLLOUT_REASON_CODES: tuple[RolloutReasonCode, ...] = (
    RolloutReasonCode(
        "HIGH_ADOPTION_HIGH_VALUE", "info", "expand_agent",
        "Agent shows strong adoption and useful output proxies in this context."),
    RolloutReasonCode(
        "HIGH_COST_LOW_VALUE", "high", "restrict_agent",
        "Agent has high cost relative to observed successful outcomes."),
    RolloutReasonCode(
        "HIGH_RISK_AGENT_CATEGORY", "high", "require_strict_guardrails",
        "Agent or task category shows elevated risk signals."),
    RolloutReasonCode(
        "LOW_RETENTION_AFTER_TRIAL", "medium", "needs_more_evidence",
        "Initial usage did not translate into retained usage."),
    RolloutReasonCode(
        "SENSITIVE_TASKS_WITHOUT_GUARDRAILS", "critical", "require_strict_guardrails",
        "Sensitive AI-agent tasks are occurring without required controls."),
    RolloutReasonCode(
        "POLICY_BYPASS_DETECTED", "critical", "pause_agent_rollout",
        "AI-agent usage bypassed required policy gates."),
    RolloutReasonCode(
        "AGENT_PORTFOLIO_OVERLAP", "medium", "restrict_agent",
        "Multiple agents appear to cover the same tasks with worse cost or risk profile."),
    RolloutReasonCode(
        "INSUFFICIENT_ROLLOUT_EVIDENCE", "medium", "needs_more_evidence",
        "Rollout recommendation lacks enough local evidence."),
    RolloutReasonCode(
        "BUDGET_THRESHOLD_EXCEEDED", "high", "require_budget_approval",
        "Estimated agent cost exceeded configured budget threshold."),
    RolloutReasonCode(
        "INCIDENT_LINKED_TO_AGENT_ROLLOUT", "critical", "pause_agent_rollout",
        "Incident evidence links to agent-generated or agent-assisted changes."),
    RolloutReasonCode(
        "ROLLOUT_PROOF_INVALID", "critical", "pause_agent_rollout",
        "Rollout proof failed verification."),
)

_BY_CODE = {r.code: r for r in ROLLOUT_REASON_CODES}


def reason(code: str) -> RolloutReasonCode | None:
    return _BY_CODE.get(code)


def is_reason(code: str) -> bool:
    return code in _BY_CODE


def worst_decision(codes: tuple[str, ...], *, default: str = "needs_more_evidence") -> str:
    """Return the most cautious/restrictive default decision across ``codes``."""
    decisions = [_BY_CODE[c].default_decision for c in codes if c in _BY_CODE]
    if not decisions:
        return default
    return max(decisions, key=lambda d: _DECISION_RANK.get(d, 0))


def decision_rank(decision: str) -> int:
    return _DECISION_RANK.get(decision, 0)
