"""CodeTrials AgentOps Control Plane.

A local-first, vendor-neutral control layer for AI coding agents. It decides which agent should run
each task, applies the right guardrails, monitors the run for early-warning signals, and intervenes
before risky work becomes a bad PR, release risk, or incident. AgentOps sits above the existing
CodeTrials trust/routing/runtime/trace/policy/release/incident systems and reuses them; it does not
reimplement them.
"""

from __future__ import annotations

from codetrials.agentops.reasons import (
    AGENTOPS_REASON_CODES,
    DECISION_STATES,
    EARLY_WARNING_SIGNALS,
    GUARDRAIL_PROFILES,
    MONITOR_DECISIONS,
    ROUTING_DECISIONS,
    SENSITIVE_TASK_CATEGORIES,
    TASK_CATEGORIES,
    TRUST_LEVELS,
    AgentOpsReasonCode,
    is_reason,
    reason,
    worst_decision,
)

__all__ = [
    "AGENTOPS_REASON_CODES",
    "DECISION_STATES",
    "EARLY_WARNING_SIGNALS",
    "GUARDRAIL_PROFILES",
    "MONITOR_DECISIONS",
    "ROUTING_DECISIONS",
    "SENSITIVE_TASK_CATEGORIES",
    "TASK_CATEGORIES",
    "TRUST_LEVELS",
    "AgentOpsReasonCode",
    "is_reason",
    "reason",
    "worst_decision",
]
