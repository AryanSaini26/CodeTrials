"""Enterprise decision states and canonical vocabularies (v2.3).

The Enterprise Agent Security Gateway does not introduce a new *access* decision taxonomy — it
reuses ``codetrials.gateway.reasons`` for every gateway/policy decision. This module only adds the
enterprise-level lifecycle states (deployment/config/integration/policy/eval/audit/proof/pilot) and
the integration and audit-event category vocabularies. Public-safe: codes and categories only.
"""

from __future__ import annotations

# Enterprise lifecycle decision states.
ENTERPRISE_STATES: tuple[str, ...] = (
    "enterprise_ready",
    "enterprise_config_missing",
    "enterprise_integration_ready",
    "enterprise_integration_failed",
    "enterprise_policy_ready",
    "enterprise_policy_invalid",
    "enterprise_eval_passed",
    "enterprise_eval_warn",
    "enterprise_eval_blocked",
    "enterprise_audit_ready",
    "enterprise_proof_valid",
    "enterprise_proof_invalid",
    "enterprise_pilot_ready",
)

# Prioritized integration categories (GitHub + MCP + CI + secrets first).
INTEGRATION_CATEGORIES: tuple[str, ...] = (
    "github_app",
    "github_actions",
    "mcp_gateway",
    "secrets_fixture",
    "local_git",
    "docker_compose",
    "helm",
    "slack_fixture",
    "jira_fixture",
    "linear_fixture",
)

# Integrations that are wired deeply in v2.3 (others are fixture stubs).
PRIORITY_INTEGRATIONS: frozenset[str] = frozenset({
    "github_app", "github_actions", "mcp_gateway", "secrets_fixture",
})

# Audit-event categories (public-safe labels only — never raw event bodies).
AUDIT_EVENT_CATEGORIES: tuple[str, ...] = (
    "enterprise_initialized",
    "integration_configured",
    "inventory_built",
    "policy_evaluated",
    "agent_call_evaluated",
    "dataflow_evaluated",
    "credential_leased",
    "action_blocked",
    "approval_required",
    "quarantine_triggered",
    "kill_triggered",
    "proof_generated",
    "report_generated",
)

# Deployment targets.
DEPLOY_TARGETS: tuple[str, ...] = ("docker-compose", "helm")

# Enterprise policy profiles.
POLICY_PROFILES: tuple[str, ...] = (
    "observe-only",
    "github-mcp-ci",
    "strict-security",
    "regulated-fintech",
    "startup-default",
)

# Risk buckets (aligned with gateway.reasons.RISK_BUCKETS).
RISK_BUCKETS: tuple[str, ...] = ("low", "medium", "high", "critical", "unknown")


def is_enterprise_state(state: str) -> bool:
    return state in ENTERPRISE_STATES


def is_priority_integration(name: str) -> bool:
    return name in PRIORITY_INTEGRATIONS


def eval_state_for_decision(decision: str) -> str:
    """Map a worst gateway decision to an enterprise evaluation lifecycle state."""
    from codetrials.gateway.reasons import decision_rank  # reuse the gateway ranking

    rank = decision_rank(decision)
    if rank <= 1:  # allow / allow_with_redaction
        return "enterprise_eval_passed"
    if rank == 2:  # warn
        return "enterprise_eval_warn"
    return "enterprise_eval_blocked"
