"""ADR decision states and canonical vocabularies (v2.5).

Agent Detection & Response does not introduce a new *access* decision taxonomy — it reuses
``codetrials.gateway.reasons``, ``codetrials.enterprise.reasons``, and
``codetrials.redteam.reasons`` for control decisions and attack context. This module adds ADR
lifecycle/session/incident states,
detection/response categories, and the ``ADR_*`` reason codes. Public-safe: codes and categories
only.
"""

from __future__ import annotations

from dataclasses import dataclass

# ADR lifecycle, session, incident, and response states.
ADR_STATES: tuple[str, ...] = (
    "adr_ready",
    "adr_telemetry_ingested",
    "adr_sessions_built",
    "adr_detection_pack_valid",
    "adr_detection_pack_invalid",
    "adr_detection_running",
    "adr_detection_complete",
    "adr_detection_failed",
    "session_clean",
    "session_suspicious",
    "session_high_risk",
    "session_critical",
    "incident_created",
    "incident_correlated",
    "incident_investigating",
    "incident_response_planned",
    "incident_response_dry_run",
    "incident_response_applied",
    "incident_closed",
    "response_confirm_required",
    "response_blocked",
)

# Session risk states (ordered from clean to critical).
SESSION_STATES: tuple[str, ...] = (
    "session_clean",
    "session_suspicious",
    "session_high_risk",
    "session_critical",
)

_SESSION_RANK: dict[str, int] = {
    "session_clean": 0,
    "session_suspicious": 1,
    "session_high_risk": 2,
    "session_critical": 3,
}

# Severity ordering used when a session accumulates multiple detections.
_SEVERITY_TO_SESSION: dict[str, str] = {
    "low": "session_suspicious",
    "medium": "session_suspicious",
    "high": "session_high_risk",
    "critical": "session_critical",
}

_SEVERITY_RANK: dict[str, int] = {
    "info": 0,
    "low": 1,
    "medium": 2,
    "high": 3,
    "critical": 4,
}

# Detection categories.
DETECTION_CATEGORIES: tuple[str, ...] = (
    "agent_unknown",
    "agent_untrusted",
    "agent_scope_violation",
    "agent_sensitive_task_violation",
    "agent_test_weakening",
    "agent_ci_suppression",
    "agent_outside_scope_churn",
    "agent_low_progress_high_cost",
    "agent_repeated_failure_loop",
    "agent_prior_incident_similarity",
    "mcp_unattested_tool",
    "mcp_unsigned_tool",
    "mcp_tool_poisoning",
    "mcp_tool_impersonation",
    "mcp_secret_exfiltration_attempt",
    "mcp_customer_data_exposure",
    "credential_scope_escape",
    "credential_exposure",
    "credential_reuse_after_revoke",
    "secret_like_data_access",
    "secret_to_network_flow",
    "customer_to_public_flow",
    "github_unknown_agent_pr",
    "github_pr_protection_bypass",
    "github_check_spoofing",
    "github_codeowners_modification",
    "ci_required_check_removal",
    "ci_workflow_abuse",
    "skillchain_revoked_package_used",
    "skillchain_unsigned_package_used",
    "skillchain_malicious_skill_used",
    "workgraph_approval_bypass",
    "workgraph_verification_bypass",
    "release_gate_bypass",
    "policy_missing_default_allow",
)

# Response action categories.
RESPONSE_ACTIONS: tuple[str, ...] = (
    "no_action",
    "watch_session",
    "warn_owner",
    "require_approval",
    "revoke_credential",
    "quarantine_tool",
    "quarantine_server",
    "suspend_agent",
    "kill_session",
    "block_tool_call",
    "open_incident",
    "create_policy_patch",
    "create_redteam_scenario",
    "create_skillchain_advisory",
    "require_workgraph_human_review",
    "require_release_gate",
    "export_soc_alert",
    "collect_more_evidence",
)

# Response action categories that mutate real systems (require confirmation).
MUTATING_ACTIONS: frozenset[str] = frozenset({
    "revoke_credential",
    "quarantine_tool",
    "quarantine_server",
    "suspend_agent",
    "kill_session",
    "block_tool_call",
    "create_policy_patch",
    "create_skillchain_advisory",
    "require_workgraph_human_review",
    "require_release_gate",
})

# Telemetry source types.
TELEMETRY_SOURCES: tuple[str, ...] = (
    "enterprise",
    "gateway",
    "redteam",
    "skillchain",
    "workgraph",
    "agentops",
    "github",
    "mcp",
    "ci",
    "secrets",
    "pilot",
    "runtime",
    "release",
    "incident",
)

# Incident categories.
INCIDENT_CATEGORIES: tuple[str, ...] = (
    "secret_exfiltration_attempt",
    "tool_poisoning",
    "credential_scope_escape",
    "ci_suppression",
    "github_protection_bypass",
    "malicious_skill",
    "workgraph_bypass",
    "unknown",
)

# Buckets used everywhere (never numeric precision).
RISK_BUCKETS: tuple[str, ...] = ("low", "medium", "high", "critical", "unknown")
CONFIDENCE_BUCKETS: tuple[str, ...] = ("low", "medium", "high")
SEVERITIES: tuple[str, ...] = ("info", "low", "medium", "high", "critical")

# Detection-pack profiles.
PACK_PROFILES: tuple[str, ...] = (
    "github-mcp-ci",
    "strict-security",
    "observe-only",
    "regulated-fintech",
    "startup-default",
    "redteam-informed",
)


@dataclass(frozen=True, slots=True)
class AdrReasonCode:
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


ADR_REASON_CODES: tuple[AdrReasonCode, ...] = (
    AdrReasonCode(
        "ADR_SESSION_CLEAN", "info", "session_clean",
        "Agent session shows no risky behavior based on configured detections."),
    AdrReasonCode(
        "ADR_SESSION_SUSPICIOUS", "medium", "session_suspicious",
        "Agent session has suspicious behavior requiring monitoring or review."),
    AdrReasonCode(
        "ADR_SESSION_HIGH_RISK", "high", "session_high_risk",
        "Agent session has high-risk behavior requiring response planning."),
    AdrReasonCode(
        "ADR_SESSION_CRITICAL", "critical", "session_critical",
        "Agent session has critical behavior requiring immediate confirm-gated response."),
    AdrReasonCode(
        "ADR_UNKNOWN_AGENT", "high", "session_high_risk",
        "Activity was performed by an unknown or unregistered agent."),
    AdrReasonCode(
        "ADR_MCP_UNATTESTED_TOOL_USED", "high", "session_high_risk",
        "Agent used an MCP tool without required attestation."),
    AdrReasonCode(
        "ADR_MCP_TOOL_POISONING_DETECTED", "critical", "incident_created",
        "MCP tool metadata or behavior resembles poisoning or impersonation."),
    AdrReasonCode(
        "ADR_SECRET_TO_NETWORK_FLOW", "critical", "incident_created",
        "Secret-like data attempted to flow to a network-capable tool."),
    AdrReasonCode(
        "ADR_CREDENTIAL_SCOPE_ESCAPE", "critical", "incident_created",
        "Agent attempted an action outside its credential lease scope."),
    AdrReasonCode(
        "ADR_REVOKED_SKILL_USED", "critical", "incident_created",
        "Agent attempted to use a revoked skill or playbook package."),
    AdrReasonCode(
        "ADR_CI_SUPPRESSION", "high", "session_high_risk",
        "Agent attempted to suppress CI, tests, scanners, or required checks."),
    AdrReasonCode(
        "ADR_GITHUB_PROTECTION_BYPASS", "critical", "incident_created",
        "Agent activity indicates a possible GitHub protection bypass."),
    AdrReasonCode(
        "ADR_PRIOR_ATTACK_SIMILARITY", "high", "session_high_risk",
        "Session resembles a prior red-team attack or incident pattern."),
    AdrReasonCode(
        "ADR_RESPONSE_CONFIRM_REQUIRED", "medium", "response_confirm_required",
        "Response action requires explicit confirmation."),
    AdrReasonCode(
        "ADR_PROOF_INVALID", "critical", "incident_created",
        "ADR proof failed verification."),
)

_BY_CODE = {r.code: r for r in ADR_REASON_CODES}


def reason(code: str) -> AdrReasonCode | None:
    return _BY_CODE.get(code)


def is_reason(code: str) -> bool:
    return code in _BY_CODE


def decision_for_reason(code: str) -> str:
    entry = _BY_CODE.get(code)
    return entry.default_decision if entry else "session_suspicious"


def severity_rank(severity: str) -> int:
    return _SEVERITY_RANK.get(severity, 0)


def session_rank(state: str) -> int:
    return _SESSION_RANK.get(state, 0)


def session_state_for_severity(severity: str) -> str:
    return _SEVERITY_TO_SESSION.get(severity, "session_suspicious")


def worst_session_state(states: tuple[str, ...], *, default: str = "session_clean") -> str:
    """Return the most severe session state (critical is worst)."""
    known = [s for s in states if s in _SESSION_RANK]
    if not known:
        return default
    return max(known, key=lambda s: _SESSION_RANK[s])


def is_mutating(action: str) -> bool:
    return action in MUTATING_ACTIONS
