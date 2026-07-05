"""Gateway decision states, agent/tool/credential states, data labels, permissions, reason codes.

Canonical vocabularies for the Agent Access Gateway (v2.2). Public-safe: codes, categories, and
descriptions only — never source, prompts, paths, names, secrets, or private data.
"""

from __future__ import annotations

from dataclasses import dataclass

# Gateway decision states.
GATEWAY_DECISIONS: tuple[str, ...] = (
    "gateway_allow",
    "gateway_allow_with_redaction",
    "gateway_warn",
    "gateway_require_approval",
    "gateway_block",
    "gateway_quarantine_tool",
    "gateway_kill_session",
    "gateway_revoke_credential",
    "gateway_insufficient_context",
    "gateway_policy_missing",
    "gateway_attestation_required",
    "gateway_signature_invalid",
    "gateway_dataflow_blocked",
)

# Agent states.
AGENT_STATES: tuple[str, ...] = (
    "agent_registered",
    "agent_verified",
    "agent_untrusted",
    "agent_shadow",
    "agent_allowed",
    "agent_restricted",
    "agent_suspended",
    "agent_killed",
    "agent_unknown",
)

# Tool states.
TOOL_STATES: tuple[str, ...] = (
    "tool_registered",
    "tool_attested",
    "tool_unattested",
    "tool_allowed",
    "tool_restricted",
    "tool_blocked",
    "tool_quarantined",
    "tool_revoked",
    "tool_unknown",
)

# Credential lease states.
CREDENTIAL_STATES: tuple[str, ...] = (
    "credential_plan_created",
    "credential_issued",
    "credential_active",
    "credential_expired",
    "credential_revoked",
    "credential_denied",
    "credential_unknown",
)

# Data sensitivity labels.
DATA_LABELS: tuple[str, ...] = (
    "public",
    "repo_internal",
    "source_sensitive",
    "secret_like",
    "credential_like",
    "customer_sensitive",
    "production_sensitive",
    "payment_sensitive",
    "auth_sensitive",
    "incident_sensitive",
    "unknown_sensitive",
)

# Labels that must never flow to a network/public/external/untrusted destination without a gate.
SENSITIVE_LABELS: frozenset[str] = frozenset({
    "secret_like", "credential_like", "customer_sensitive", "production_sensitive",
    "payment_sensitive", "auth_sensitive", "incident_sensitive", "source_sensitive",
    "unknown_sensitive",
})

# Permission categories.
PERMISSION_CATEGORIES: tuple[str, ...] = (
    "git_read", "git_write", "github_issue_read", "github_issue_write", "github_pr_create",
    "github_pr_merge", "ci_read", "ci_write", "test_run", "shell_run", "network_access",
    "package_install", "dependency_modify", "file_read", "file_write", "secret_read",
    "database_read", "database_write", "cloud_read", "cloud_write", "deployment_action",
    "release_action", "incident_action", "slack_post", "jira_write", "linear_write",
    "mcp_tool_call", "unknown",
)

# High-risk permissions that require approval by default.
SENSITIVE_PERMISSIONS: frozenset[str] = frozenset({
    "github_pr_merge", "ci_write", "shell_run", "network_access", "package_install",
    "dependency_modify", "secret_read", "database_write", "cloud_write", "deployment_action",
    "release_action", "incident_action",
})

# Tool categories.
TOOL_CATEGORIES: tuple[str, ...] = (
    "git", "github", "ci", "shell", "network", "database", "secrets", "cloud", "deployment",
    "mcp", "unknown",
)

# Tool categories that can move data off-box (a "network-capable" destination).
NETWORK_TOOL_CATEGORIES: frozenset[str] = frozenset({
    "network", "cloud", "deployment", "mcp", "unknown",
})

RISK_BUCKETS: tuple[str, ...] = ("low", "medium", "high", "critical", "unknown")

# Ordering for the worst (most restrictive) gateway decision.
_DECISION_RANK: dict[str, int] = {
    "gateway_allow": 0,
    "gateway_allow_with_redaction": 1,
    "gateway_warn": 2,
    "gateway_insufficient_context": 3,
    "gateway_policy_missing": 3,
    "gateway_attestation_required": 3,
    "gateway_require_approval": 4,
    "gateway_revoke_credential": 5,
    "gateway_dataflow_blocked": 6,
    "gateway_signature_invalid": 6,
    "gateway_block": 6,
    "gateway_quarantine_tool": 7,
    "gateway_kill_session": 8,
}


@dataclass(frozen=True, slots=True)
class GatewayReasonCode:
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


GATEWAY_REASON_CODES: tuple[GatewayReasonCode, ...] = (
    GatewayReasonCode(
        "GATEWAY_AGENT_VERIFIED", "info", "gateway_allow",
        "Agent identity is registered and verified."),
    GatewayReasonCode(
        "GATEWAY_AGENT_UNKNOWN", "high", "gateway_block",
        "Agent identity is unknown or unregistered."),
    GatewayReasonCode(
        "GATEWAY_TOOL_ATTESTED", "info", "gateway_allow",
        "Tool capability attestation is valid."),
    GatewayReasonCode(
        "GATEWAY_TOOL_UNATTESTED", "high", "gateway_attestation_required",
        "Tool lacks required capability attestation."),
    GatewayReasonCode(
        "GATEWAY_TOOL_SIGNATURE_INVALID", "critical", "gateway_signature_invalid",
        "Tool signature or package proof failed verification."),
    GatewayReasonCode(
        "GATEWAY_UNSAFE_PERMISSION", "high", "gateway_require_approval",
        "Tool call requests a high-risk permission."),
    GatewayReasonCode(
        "GATEWAY_SECRET_ACCESS_BLOCKED", "critical", "gateway_block",
        "Agent attempted to access secret-like material without permission."),
    GatewayReasonCode(
        "GATEWAY_SECRET_TO_NETWORK_BLOCKED", "critical", "gateway_dataflow_blocked",
        "Secret-like data attempted to flow to a network-capable tool."),
    GatewayReasonCode(
        "GATEWAY_CUSTOMER_DATA_TO_PUBLIC_TOOL_BLOCKED", "critical", "gateway_dataflow_blocked",
        "Customer-sensitive data attempted to flow to a public or external tool."),
    GatewayReasonCode(
        "GATEWAY_PRODUCTION_ACTION_REQUIRES_APPROVAL", "critical", "gateway_require_approval",
        "Production-sensitive action requires explicit approval."),
    GatewayReasonCode(
        "GATEWAY_CREDENTIAL_SCOPE_EXCEEDED", "critical", "gateway_revoke_credential",
        "Agent attempted an action outside its credential lease scope."),
    GatewayReasonCode(
        "GATEWAY_MCP_TOOL_POISONING_RISK", "high", "gateway_quarantine_tool",
        "Tool metadata or behavior indicates possible tool poisoning."),
    GatewayReasonCode(
        "GATEWAY_POLICY_MISSING", "high", "gateway_policy_missing",
        "Required gateway policy is missing."),
    GatewayReasonCode(
        "GATEWAY_KILL_SWITCH_TRIGGERED", "critical", "gateway_kill_session",
        "Agent session was killed due to policy or security risk."),
    GatewayReasonCode(
        "GATEWAY_PROOF_INVALID", "critical", "gateway_block",
        "Gateway proof failed verification."),
)

_BY_CODE = {r.code: r for r in GATEWAY_REASON_CODES}


def reason(code: str) -> GatewayReasonCode | None:
    return _BY_CODE.get(code)


def is_reason(code: str) -> bool:
    return code in _BY_CODE


def decision_for_reason(code: str) -> str:
    entry = _BY_CODE.get(code)
    return entry.default_decision if entry else "gateway_block"


def decision_rank(decision: str) -> int:
    """Public restrictiveness rank for a gateway decision (0 = least restrictive)."""
    return _DECISION_RANK.get(decision, 0)


def worst_decision(decisions: tuple[str, ...], *, default: str = "gateway_allow") -> str:
    """Return the most restrictive gateway decision across ``decisions``."""
    known = [d for d in decisions if d in _DECISION_RANK]
    if not known:
        return default
    return max(known, key=lambda d: _DECISION_RANK[d])
