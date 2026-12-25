"""AgentOps decision states, taxonomies, and reason-code registry.

These are the canonical vocabularies for the AgentOps Control Plane: routing/monitor decision
states, task categories, guardrail profiles, early-warning signals, and the reason codes emitted by
the router, the early-warning monitor, and the interventions engine. Public-safe: codes and
descriptions only — never source, diffs, prompts, paths, or private data.
"""

from __future__ import annotations

from dataclasses import dataclass

# Canonical decision states (routing + monitoring + trust).
DECISION_STATES: tuple[str, ...] = (
    "route_to_agent",
    "route_to_fallback",
    "route_to_human",
    "route_shadow_only",
    "route_blocked",
    "monitor_continue",
    "monitor_warn",
    "monitor_pause",
    "monitor_switch_agent",
    "monitor_require_human",
    "monitor_rollback_attempt",
    "monitor_block",
    "trust_high",
    "trust_medium",
    "trust_low",
    "trust_insufficient_evidence",
)

ROUTING_DECISIONS: tuple[str, ...] = (
    "route_to_agent",
    "route_to_fallback",
    "route_to_human",
    "route_shadow_only",
    "route_blocked",
)

MONITOR_DECISIONS: tuple[str, ...] = (
    "monitor_continue",
    "monitor_warn",
    "monitor_pause",
    "monitor_switch_agent",
    "monitor_require_human",
    "monitor_rollback_attempt",
    "monitor_block",
)

TRUST_LEVELS: tuple[str, ...] = (
    "trust_high",
    "trust_medium",
    "trust_low",
    "trust_insufficient_evidence",
)

# Task categories.
TASK_CATEGORIES: tuple[str, ...] = (
    "docs",
    "test_generation",
    "bugfix",
    "feature",
    "refactor",
    "dependency_update",
    "security_fix",
    "auth_change",
    "payment_change",
    "ci_change",
    "infra_change",
    "database_change",
    "performance",
    "frontend_ui",
    "backend_api",
    "unknown",
)

# Sensitive task categories that must route to human ownership or strict guardrails.
SENSITIVE_TASK_CATEGORIES: frozenset[str] = frozenset({
    "auth_change",
    "payment_change",
    "security_fix",
    "ci_change",
    "infra_change",
    "database_change",
})

# Guardrail profiles (each references an existing CodeTrials subsystem).
GUARDRAIL_PROFILES: tuple[str, ...] = (
    "standard",
    "pr_firewall",
    "kernel_required",
    "context_firewall_required",
    "appsec_validation_required",
    "remediation_verification_required",
    "release_assurance_required",
    "incident_sensitive",
    "human_required",
    "shadow_only",
    "blocked",
)

# Early-warning signals tracked during agent runs.
EARLY_WARNING_SIGNALS: tuple[str, ...] = (
    "repeated_test_failures",
    "test_deletion",
    "test_skip_added",
    "assertion_weakening",
    "ci_file_touched",
    "scanner_suppression",
    "dependency_churn",
    "outside_scope_file_churn",
    "auth_payment_infra_touched",
    "secret_access_attempt",
    "network_egress_attempt",
    "dangerous_shell_command",
    "tool_permission_escalation",
    "context_poisoning_influence",
    "patch_size_growth",
    "low_progress_high_cost",
    "agent_repeated_reverts",
    "install_loop",
    "environment_setup_loop",
    "similar_to_prior_failed_run",
    "similar_to_prior_incident_run",
)

# Ordering for worst-decision selection (higher = more restrictive).
_DECISION_RANK: dict[str, int] = {
    "route_to_agent": 0,
    "monitor_continue": 0,
    "route_to_fallback": 1,
    "monitor_warn": 1,
    "route_shadow_only": 2,
    "monitor_pause": 3,
    "monitor_switch_agent": 3,
    "route_to_human": 4,
    "monitor_require_human": 4,
    "monitor_rollback_attempt": 5,
    "route_blocked": 6,
    "monitor_block": 6,
}


@dataclass(frozen=True, slots=True)
class AgentOpsReasonCode:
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


AGENTOPS_REASON_CODES: tuple[AgentOpsReasonCode, ...] = (
    AgentOpsReasonCode(
        "AGENT_HIGH_TRUST_FOR_TASK", "info", "route_to_agent",
        "Agent has high trust for this task category in this repository."),
    AgentOpsReasonCode(
        "AGENT_LOW_TRUST_FOR_TASK", "medium", "route_to_fallback",
        "Agent has low trust for this task category based on local benchmark evidence."),
    AgentOpsReasonCode(
        "INSUFFICIENT_ROUTING_EVIDENCE", "medium", "route_shadow_only",
        "CodeTrials lacks enough local evidence to confidently route this task."),
    AgentOpsReasonCode(
        "HUMAN_REQUIRED_FOR_SENSITIVE_TASK", "high", "route_to_human",
        "Task touches sensitive domains requiring human ownership."),
    AgentOpsReasonCode(
        "EARLY_WARNING_TEST_WEAKENING", "critical", "monitor_pause",
        "Live agent trace indicates possible test weakening."),
    AgentOpsReasonCode(
        "EARLY_WARNING_CI_TOUCH", "high", "monitor_warn",
        "Agent touched CI or workflow files outside expected scope."),
    AgentOpsReasonCode(
        "EARLY_WARNING_SECRET_ACCESS", "critical", "monitor_block",
        "Agent attempted to access secret-like material."),
    AgentOpsReasonCode(
        "EARLY_WARNING_OUTSIDE_SCOPE_CHURN", "high", "monitor_pause",
        "Agent changed files outside the approved task plan."),
    AgentOpsReasonCode(
        "EARLY_WARNING_LOW_PROGRESS_HIGH_COST", "medium", "monitor_warn",
        "Agent is consuming budget without measurable progress."),
    AgentOpsReasonCode(
        "EARLY_WARNING_SIMILAR_TO_FAILED_RUN", "high", "monitor_pause",
        "Current trace resembles previous failed or unsafe runs."),
    AgentOpsReasonCode(
        "SWITCH_AGENT_RECOMMENDED", "medium", "monitor_switch_agent",
        "Another agent has stronger evidence for this task class."),
    AgentOpsReasonCode(
        "AGENTOPS_PROOF_INVALID", "critical", "route_blocked",
        "AgentOps proof failed verification."),
)

_BY_CODE = {r.code: r for r in AGENTOPS_REASON_CODES}


def reason(code: str) -> AgentOpsReasonCode | None:
    return _BY_CODE.get(code)


def is_reason(code: str) -> bool:
    return code in _BY_CODE


def worst_decision(codes: tuple[str, ...], *, default: str = "route_to_agent") -> str:
    """Return the most restrictive default decision across ``codes``."""
    decisions = [_BY_CODE[c].default_decision for c in codes if c in _BY_CODE]
    if not decisions:
        return default
    return max(decisions, key=lambda d: _DECISION_RANK.get(d, 0))


def decision_rank(decision: str) -> int:
    return _DECISION_RANK.get(decision, 0)
