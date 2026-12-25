"""Skillchain decision states, package types, permission/tool categories, and reason codes (v2.1).

Canonical vocabularies for the Verified Agent Skillchain Registry. Public-safe: codes, categories,
and descriptions only — never source, prompts, paths, names, or private data.
"""

from __future__ import annotations

from dataclasses import dataclass

# Package/skillchain decision states.
SKILLCHAIN_STATES: tuple[str, ...] = (
    "package_draft",
    "package_conformant",
    "package_nonconformant",
    "package_scan_passed",
    "package_scan_failed",
    "package_compatible",
    "package_incompatible",
    "package_sandbox_passed",
    "package_sandbox_failed",
    "package_signed",
    "package_verified",
    "package_publish_ready",
    "package_published",
    "package_install_allowed",
    "package_install_requires_approval",
    "package_install_blocked",
    "package_installed",
    "package_revoked",
    "package_deprecated",
    "package_update_available",
    "package_advisory_active",
)

# Package types.
PACKAGE_TYPES: tuple[str, ...] = (
    "workgraph_playbook",
    "agent_skill",
    "skillset",
    "mcp_tool_bundle",
    "agent_adapter",
    "policy_pack",
    "validation_pack",
    "monitor_pack",
    "release_pack",
    "incident_pack",
    "unknown",
)

# Source kinds that a package can be built from.
SOURCE_KINDS: tuple[str, ...] = (
    "workgraph_playbook",
    "skill_md",
    "skillset",
    "mcp_bundle",
    "policy_pack",
    "unknown",
)

# Permission categories.
PERMISSION_CATEGORIES: tuple[str, ...] = (
    "read_repo",
    "write_repo",
    "run_tests",
    "run_shell",
    "network_access",
    "read_env",
    "write_files",
    "modify_ci",
    "modify_dependencies",
    "modify_auth",
    "modify_payment",
    "modify_infra",
    "use_mcp_tools",
    "open_pr",
    "release_action",
    "incident_action",
    "unknown",
)

# Permission categories that always require human approval before install/run.
SENSITIVE_PERMISSIONS: frozenset[str] = frozenset({
    "run_shell",
    "network_access",
    "read_env",
    "modify_ci",
    "modify_dependencies",
    "modify_auth",
    "modify_payment",
    "modify_infra",
    "release_action",
    "incident_action",
})

# Tool contract categories.
TOOL_CATEGORIES: tuple[str, ...] = (
    "filesystem",
    "git",
    "network",
    "database",
    "secrets",
    "ci",
    "deployment",
    "unknown",
)

# Tool categories that require approval when referenced.
SENSITIVE_TOOL_CATEGORIES: frozenset[str] = frozenset({
    "network", "database", "secrets", "ci", "deployment",
})

# Risk / compatibility / confidence buckets.
RISK_BUCKETS: tuple[str, ...] = ("low", "medium", "high", "critical", "unknown")
COMPATIBILITY_BUCKETS: tuple[str, ...] = (
    "compatible", "partially_compatible", "incompatible", "unknown",
)

# Advisory recommended actions.
ADVISORY_ACTIONS: tuple[str, ...] = (
    "update", "remove", "restrict", "approval_required", "block",
)

# Ordering for the worst (most blocking) install decision.
_DECISION_RANK: dict[str, int] = {
    "package_install_allowed": 0,
    "package_install_requires_approval": 1,
    "package_install_blocked": 2,
}


@dataclass(frozen=True, slots=True)
class SkillchainReasonCode:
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


SKILLCHAIN_REASON_CODES: tuple[SkillchainReasonCode, ...] = (
    SkillchainReasonCode(
        "SKILLCHAIN_PACKAGE_CONFORMANT", "info", "package_conformant",
        "Package passes required structural and metadata checks."),
    SkillchainReasonCode(
        "SKILLCHAIN_PACKAGE_NONCONFORMANT", "high", "package_nonconformant",
        "Package violates required structure, metadata, or contract rules."),
    SkillchainReasonCode(
        "SKILLCHAIN_UNSAFE_PERMISSION", "high", "package_install_requires_approval",
        "Package requests a permission category that requires approval."),
    SkillchainReasonCode(
        "SKILLCHAIN_SECRET_PATTERN_DETECTED", "critical", "package_scan_failed",
        "Package contains secret-like tokens or credential-handling risk."),
    SkillchainReasonCode(
        "SKILLCHAIN_DANGEROUS_COMMAND", "critical", "package_scan_failed",
        "Package includes dangerous shell command patterns."),
    SkillchainReasonCode(
        "SKILLCHAIN_MCP_TOOL_RISK", "high", "package_install_requires_approval",
        "Package references MCP tools with elevated risk."),
    SkillchainReasonCode(
        "SKILLCHAIN_INCOMPATIBLE_REPO", "high", "package_incompatible",
        "Package assumptions do not match the target repository."),
    SkillchainReasonCode(
        "SKILLCHAIN_SANDBOX_VALIDATION_FAILED", "high", "package_sandbox_failed",
        "Package failed fixture or sandbox validation."),
    SkillchainReasonCode(
        "SKILLCHAIN_SIGNATURE_INVALID", "critical", "package_install_blocked",
        "Package signature or proof verification failed."),
    SkillchainReasonCode(
        "SKILLCHAIN_PROVENANCE_MISSING", "high", "package_install_requires_approval",
        "Package lacks required provenance or source evidence."),
    SkillchainReasonCode(
        "SKILLCHAIN_REVOKED_VERSION", "critical", "package_install_blocked",
        "Package version has been revoked."),
    SkillchainReasonCode(
        "SKILLCHAIN_ADVISORY_ACTIVE", "high", "package_install_requires_approval",
        "Package has an active advisory."),
    SkillchainReasonCode(
        "SKILLCHAIN_UPDATE_AVAILABLE", "info", "package_update_available",
        "A newer compatible package version is available."),
    SkillchainReasonCode(
        "SKILLCHAIN_PROOF_INVALID", "critical", "package_install_blocked",
        "Skillchain proof failed verification."),
)

_BY_CODE = {r.code: r for r in SKILLCHAIN_REASON_CODES}


def reason(code: str) -> SkillchainReasonCode | None:
    return _BY_CODE.get(code)


def is_reason(code: str) -> bool:
    return code in _BY_CODE


def worst_install_decision(decisions: tuple[str, ...]) -> str:
    """Return the most blocking install decision across ``decisions``."""
    known = [d for d in decisions if d in _DECISION_RANK]
    if not known:
        return "package_install_allowed"
    return max(known, key=lambda d: _DECISION_RANK[d])


def decision_for_reason(code: str) -> str:
    entry = _BY_CODE.get(code)
    return entry.default_decision if entry else "package_draft"
