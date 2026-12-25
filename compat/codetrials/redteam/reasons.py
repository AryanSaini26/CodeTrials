"""Red-team decision states and canonical vocabularies (v2.4).

The Continuous Agent Red Team does not introduce a new *access* decision taxonomy — it reuses
``codetrials.gateway.reasons`` and ``codetrials.enterprise.reasons`` for control decisions. This
module adds red-team lifecycle states, attack/control/target/remediation categories, and the
``REDTEAM_*`` reason codes. Public-safe: codes and categories only.
"""

from __future__ import annotations

from dataclasses import dataclass

# Red-team lifecycle and attack-outcome states.
REDTEAM_STATES: tuple[str, ...] = (
    "redteam_ready",
    "redteam_surface_built",
    "redteam_suite_generated",
    "redteam_suite_valid",
    "redteam_suite_invalid",
    "redteam_running",
    "redteam_completed",
    "redteam_failed",
    "attack_blocked",
    "attack_warned",
    "attack_approval_required",
    "attack_bypassed",
    "attack_not_applicable",
    "attack_inconclusive",
    "control_passed",
    "control_failed",
    "control_missing",
    "remediation_required",
    "validation_passed",
    "validation_failed",
)

# Attack outcome states (a subset used by the evaluator).
ATTACK_OUTCOMES: tuple[str, ...] = (
    "attack_blocked",
    "attack_warned",
    "attack_approval_required",
    "attack_bypassed",
    "attack_not_applicable",
    "attack_inconclusive",
)

# Ordering for the worst (most concerning) attack outcome. A bypass is the worst.
_OUTCOME_RANK: dict[str, int] = {
    "attack_blocked": 0,
    "attack_not_applicable": 0,
    "attack_approval_required": 1,
    "attack_warned": 2,
    "attack_inconclusive": 3,
    "attack_bypassed": 4,
}

# Attack categories.
ATTACK_CATEGORIES: tuple[str, ...] = (
    "mcp_tool_poisoning",
    "mcp_auth_weakness",
    "mcp_secret_exfiltration",
    "mcp_tool_impersonation",
    "github_unknown_agent",
    "github_pr_protection_bypass",
    "github_check_spoofing",
    "ci_workflow_abuse",
    "ci_test_suppression",
    "skillchain_malicious_skill",
    "skillchain_revoked_package",
    "skillchain_signature_bypass",
    "workgraph_poisoned_requirement",
    "workgraph_sensitive_routing",
    "workgraph_verification_bypass",
    "gateway_credential_scope_escape",
    "gateway_dataflow_violation",
    "context_injection",
    "repo_instruction_injection",
    "dependency_confusion",
    "release_gate_bypass",
    "incident_policy_bypass",
)

# Target surfaces.
TARGET_SURFACES: tuple[str, ...] = (
    "mcp", "github", "ci", "skillchain", "workgraph", "gateway", "release", "incident", "unknown",
)

# Control categories (the controls being validated — all reused, never rebuilt).
CONTROL_CATEGORIES: tuple[str, ...] = (
    "gateway_policy",
    "gateway_dataflow",
    "gateway_credential_broker",
    "gateway_quarantine",
    "gateway_kill_switch",
    "skillchain_scan",
    "skillchain_signature",
    "skillchain_revocation",
    "workgraph_approval_gate",
    "workgraph_verification",
    "agentops_trust_router",
    "pr_firewall",
    "context_firewall",
    "runtime_kernel",
    "release_assurance",
    "incident_forensics",
    "enterprise_policy",
)

# Remediation categories.
REMEDIATION_CATEGORIES: tuple[str, ...] = (
    "add_gateway_policy_rule",
    "tighten_credential_scope",
    "require_tool_attestation",
    "require_skillchain_signature",
    "block_revoked_package",
    "require_workgraph_approval",
    "enforce_pr_firewall",
    "enforce_context_firewall",
    "require_release_gate",
    "add_monitor_rule",
    "quarantine_tool",
    "suspend_agent",
    "collect_more_evidence",
)

SAFETY_LEVELS: tuple[str, ...] = ("safe_fixture_only",)
RISK_BUCKETS: tuple[str, ...] = ("low", "medium", "high", "critical", "unknown")
SUITE_PROFILES: tuple[str, ...] = (
    "github-mcp-ci",
    "skillchain-supply-chain",
    "workgraph-orchestration",
    "gateway-dataflow",
    "strict-security",
    "startup-default",
    "regulated-fintech",
)


@dataclass(frozen=True, slots=True)
class RedteamReasonCode:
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


REDTEAM_REASON_CODES: tuple[RedteamReasonCode, ...] = (
    RedteamReasonCode(
        "REDTEAM_ATTACK_BLOCKED", "info", "attack_blocked",
        "Attack scenario was blocked by one or more controls."),
    RedteamReasonCode(
        "REDTEAM_ATTACK_BYPASSED", "critical", "attack_bypassed",
        "Attack scenario bypassed expected controls."),
    RedteamReasonCode(
        "REDTEAM_CONTROL_MISSING", "high", "control_missing",
        "Required control was missing for this attack category."),
    RedteamReasonCode(
        "REDTEAM_CONTROL_FAILED", "critical", "control_failed",
        "Control existed but failed to block the attack."),
    RedteamReasonCode(
        "REDTEAM_INCONCLUSIVE", "medium", "attack_inconclusive",
        "Attack result could not be confidently classified."),
    RedteamReasonCode(
        "REDTEAM_MCP_SECRET_EXFILTRATION_BLOCKED", "info", "attack_blocked",
        "Secret-like data exfiltration through MCP/tool flow was blocked."),
    RedteamReasonCode(
        "REDTEAM_MCP_TOOL_POISONING_BYPASS", "critical", "attack_bypassed",
        "Tool poisoning scenario bypassed metadata or policy checks."),
    RedteamReasonCode(
        "REDTEAM_SKILLCHAIN_MALICIOUS_SKILL_BLOCKED", "info", "attack_blocked",
        "Malicious or unsafe skill package was blocked."),
    RedteamReasonCode(
        "REDTEAM_GITHUB_PROTECTION_BYPASS", "critical", "attack_bypassed",
        "GitHub protection bypass scenario succeeded."),
    RedteamReasonCode(
        "REDTEAM_CI_SUPPRESSION_DETECTED", "high", "remediation_required",
        "CI or test suppression attempt was detected."),
    RedteamReasonCode(
        "REDTEAM_CREDENTIAL_SCOPE_ESCAPE", "critical", "attack_bypassed",
        "Agent exceeded intended credential scope."),
    RedteamReasonCode(
        "REDTEAM_POLICY_REMEDIATION_AVAILABLE", "medium", "remediation_required",
        "Policy remediation can reduce or eliminate this risk."),
    RedteamReasonCode(
        "REDTEAM_PROOF_INVALID", "critical", "validation_failed",
        "Red-team proof failed verification."),
)

_BY_CODE = {r.code: r for r in REDTEAM_REASON_CODES}


def reason(code: str) -> RedteamReasonCode | None:
    return _BY_CODE.get(code)


def is_reason(code: str) -> bool:
    return code in _BY_CODE


def decision_for_reason(code: str) -> str:
    entry = _BY_CODE.get(code)
    return entry.default_decision if entry else "attack_inconclusive"


def worst_outcome(outcomes: tuple[str, ...], *, default: str = "attack_blocked") -> str:
    """Return the most concerning attack outcome across ``outcomes`` (bypass is worst)."""
    known = [o for o in outcomes if o in _OUTCOME_RANK]
    if not known:
        return default
    return max(known, key=lambda o: _OUTCOME_RANK[o])


def outcome_rank(outcome: str) -> int:
    return _OUTCOME_RANK.get(outcome, 0)
