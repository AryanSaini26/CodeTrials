"""WorkGraph decision states, node types, guardrail profiles, and reason-code registry (v2.0).

Canonical vocabularies for the Agentic WorkGraph Orchestrator. Public-safe: codes and descriptions
only — never source, diffs, prompts, paths, names, or private data.
"""

from __future__ import annotations

from dataclasses import dataclass

# Graph-level decision states.
GRAPH_STATES: tuple[str, ...] = (
    "graph_draft",
    "graph_validated",
    "graph_simulated",
    "graph_routed",
    "graph_approval_required",
    "graph_ready",
    "graph_running",
    "graph_paused",
    "graph_failed",
    "graph_partially_verified",
    "graph_verified",
    "graph_integrating",
    "graph_integration_failed",
    "graph_release_blocked",
    "graph_complete",
    "graph_playbook_candidate",
)

# Node-level decision states.
NODE_STATES: tuple[str, ...] = (
    "node_ready",
    "node_blocked",
    "node_running",
    "node_paused",
    "node_failed",
    "node_verified",
    "node_retry_required",
    "node_human_required",
    "node_integrated",
)

# Playbook decision states.
PLAYBOOK_STATES: tuple[str, ...] = (
    "playbook_draft",
    "playbook_verified",
    "playbook_rejected",
)

# WorkGraph node types.
NODE_TYPES: tuple[str, ...] = (
    "requirements",
    "architecture",
    "repo_impact",
    "data_model",
    "database_migration",
    "backend_api",
    "frontend_ui",
    "test_generation",
    "integration_test",
    "security_validation",
    "dependency_update",
    "ci_update",
    "documentation",
    "observability",
    "release_assurance",
    "incident_sensitive",
    "integration",
    "human_review",
    "unknown",
)

# Node types that must route to human ownership or strict guardrails.
SENSITIVE_NODE_TYPES: frozenset[str] = frozenset({
    "database_migration",
    "security_validation",
    "dependency_update",
    "ci_update",
    "incident_sensitive",
})

# Map a node type to an AgentOps task category for routing.
NODE_TYPE_TO_TASK_CATEGORY: dict[str, str] = {
    "requirements": "docs",
    "architecture": "docs",
    "repo_impact": "docs",
    "data_model": "database_change",
    "database_migration": "database_change",
    "backend_api": "backend_api",
    "frontend_ui": "frontend_ui",
    "test_generation": "test_generation",
    "integration_test": "test_generation",
    "security_validation": "security_fix",
    "dependency_update": "dependency_update",
    "ci_update": "ci_change",
    "documentation": "docs",
    "observability": "performance",
    "release_assurance": "ci_change",
    "incident_sensitive": "security_fix",
    "integration": "backend_api",
    "human_review": "unknown",
    "unknown": "unknown",
}

# WorkGraph guardrail profiles (reuse AgentOps guardrails + WorkGraph aliases).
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
    "workgraph_integration_required",
    "workgraph_release_gate_required",
    "workgraph_playbook_candidate",
)

# Ambiguity categories for the requirement guard.
AMBIGUITY_CATEGORIES: tuple[str, ...] = (
    "missing_acceptance_criteria",
    "unclear_scope",
    "sensitive_domain_without_constraints",
    "unknown_data_model",
    "unknown_auth_behavior",
    "missing_test_expectations",
    "conflicting_non_goals",
    "unknown_release_risk",
)

# Edge types.
EDGE_TYPES: tuple[str, ...] = ("depends_on", "blocks", "feeds", "verifies", "integrates")

# Verification contract types.
VERIFICATION_CONTRACTS: tuple[str, ...] = (
    "unit_tests",
    "integration_tests",
    "typecheck",
    "lint",
    "security_validation",
    "appsec_validation",
    "api_contract",
    "data_migration_check",
    "docs_check",
    "policy_gate",
    "release_precheck",
    "human_review",
    "custom_fixture_check",
)

# Conflict categories.
CONFLICT_CATEGORIES: tuple[str, ...] = (
    "file_conflict",
    "schema_conflict",
    "api_contract_conflict",
    "test_conflict",
    "dependency_conflict",
    "migration_conflict",
    "configuration_conflict",
    "semantic_conflict_unknown",
)

# Ordering for worst-state selection (higher = more blocking / more cautious).
_STATE_RANK: dict[str, int] = {
    "graph_complete": 0, "graph_verified": 0, "node_verified": 0, "node_integrated": 0,
    "graph_ready": 1, "node_ready": 1, "graph_routed": 1,
    "graph_partially_verified": 2, "node_retry_required": 2,
    "graph_paused": 3, "node_paused": 3, "node_blocked": 3,
    "graph_approval_required": 4, "node_human_required": 4,
    "graph_integration_failed": 5, "node_failed": 5,
    "graph_release_blocked": 6,
    "graph_failed": 7,
}


@dataclass(frozen=True, slots=True)
class WorkGraphReasonCode:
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


WORKGRAPH_REASON_CODES: tuple[WorkGraphReasonCode, ...] = (
    WorkGraphReasonCode(
        "WORKGRAPH_REQUIREMENT_AMBIGUOUS", "medium", "graph_approval_required",
        "Requirement is too ambiguous for safe execution without clarification or human approval."),
    WorkGraphReasonCode(
        "WORKGRAPH_HIGH_RISK_SCOPE", "high", "graph_approval_required",
        "WorkGraph touches sensitive or high-blast-radius domains."),
    WorkGraphReasonCode(
        "WORKGRAPH_NODE_DEPENDENCY_BLOCKED", "high", "node_blocked",
        "Node cannot run because an upstream dependency failed or is unverified."),
    WorkGraphReasonCode(
        "WORKGRAPH_NODE_LOW_TRUST_AGENT", "medium", "node_human_required",
        "No sufficiently trusted agent exists for this node type."),
    WorkGraphReasonCode(
        "WORKGRAPH_NODE_MONITOR_PAUSE", "high", "node_paused",
        "Early-warning monitor paused node execution."),
    WorkGraphReasonCode(
        "WORKGRAPH_NODE_VERIFICATION_FAILED", "high", "node_retry_required",
        "Node output failed required verification."),
    WorkGraphReasonCode(
        "WORKGRAPH_INTEGRATION_CONFLICT", "high", "graph_integration_failed",
        "Integration branch has conflicts or incompatible node outputs."),
    WorkGraphReasonCode(
        "WORKGRAPH_RELEASE_GATE_BLOCKED", "critical", "graph_release_blocked",
        "Release Assurance blocked the integrated WorkGraph output."),
    WorkGraphReasonCode(
        "WORKGRAPH_RETRY_BUDGET_EXCEEDED", "high", "graph_paused",
        "Retry budget was exceeded."),
    WorkGraphReasonCode(
        "WORKGRAPH_COST_BUDGET_EXCEEDED", "high", "graph_approval_required",
        "Estimated or actual cost exceeded configured budget."),
    WorkGraphReasonCode(
        "WORKGRAPH_PROOF_INVALID", "critical", "graph_failed",
        "WorkGraph proof failed verification."),
    WorkGraphReasonCode(
        "PLAYBOOK_VERIFICATION_FAILED", "high", "playbook_rejected",
        "Verified playbook could not be reproduced or validated."),
)

_BY_CODE = {r.code: r for r in WORKGRAPH_REASON_CODES}


def reason(code: str) -> WorkGraphReasonCode | None:
    return _BY_CODE.get(code)


def is_reason(code: str) -> bool:
    return code in _BY_CODE


def worst_state(states: tuple[str, ...], *, default: str = "graph_ready") -> str:
    """Return the most blocking/cautious state across ``states``."""
    known = [s for s in states if s in _STATE_RANK]
    if not known:
        return default
    return max(known, key=lambda s: _STATE_RANK.get(s, 0))


def state_rank(state: str) -> int:
    return _STATE_RANK.get(state, 0)


def task_category_for(node_type: str) -> str:
    return NODE_TYPE_TO_TASK_CATEGORY.get(node_type, "unknown")
