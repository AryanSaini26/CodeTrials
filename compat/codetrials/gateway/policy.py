"""Gateway policy engine (Phase 8).

The live decision point for agent→tool calls. It combines agent identity/status, tool attestation
and signature, inferred permissions, task context, credential-lease scope, and data-flow rules into
one gateway decision. Public-safe: decisions, reason codes, and category buckets. A missing policy
is itself a decision (`gateway_policy_missing`).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

import yaml

from codetrials.gateway.agents import AgentIdentity
from codetrials.gateway.call import CallDecision, GatewayCall
from codetrials.gateway.context import GatewayContext
from codetrials.gateway.credentials import CredentialLease, lease_covers
from codetrials.gateway.reasons import (
    NETWORK_TOOL_CATEGORIES,
    PERMISSION_CATEGORIES,
    SENSITIVE_PERMISSIONS,
    worst_decision,
)
from codetrials.gateway.tools import GatewayTool

_PRODUCTION_LABELS = frozenset({"production_sensitive"})
_SECRETY_LABELS = frozenset({"secret_like", "credential_like"})


def default_policy() -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "allowed_agent_providers": ["anthropic", "openai", "github", "cursor", "openhands",
                                    "internal"],
        "blocked_permission_categories": [],
        "require_attestation": True,
        "require_signature": True,
        "require_context": True,
        "min_agent_trust_level": "low",
        "sensitive_data_to_network": "block",
        "customer_data_to_public": "block",
        "production_action": "require_approval",
        "secret_access": "require_approval",
        "credential_scope_enforced": True,
        "offline_only": True,
        "note": "Gateway policy: agents, tools, permissions, data-flow rules, and decisions only.",
    }


def validate_policy(policy: dict[str, object]) -> list[str]:
    errors: list[str] = []
    if str(policy.get("schema_version", "")) == "":
        errors.append("schema_version required")
    blocked = policy.get("blocked_permission_categories", [])
    if not isinstance(blocked, list):
        errors.append("blocked_permission_categories must be a list")
    else:
        bad = [str(p) for p in cast("list[object]", blocked) if str(p) not in PERMISSION_CATEGORIES]
        if bad:
            errors.append(f"invalid permission categories: {', '.join(bad)}")
    trust = str(policy.get("min_agent_trust_level", "low"))
    if trust not in {"low", "medium", "high", "unknown"}:
        errors.append(f"invalid min_agent_trust_level: {trust}")
    return errors


def load_policy(text: str) -> dict[str, object]:
    raw = yaml.safe_load(text)
    return cast("dict[str, object]", raw) if isinstance(raw, dict) else {}


def evaluate_call(
    call: GatewayCall, *,
    agent: AgentIdentity | None = None,
    tool: GatewayTool | None = None,
    context: GatewayContext | None = None,
    lease: CredentialLease | None = None,
    attestation_valid: bool | None = None,
    policy: dict[str, object] | None = None,
) -> CallDecision:
    if policy is None:
        return CallDecision(
            call_id=call.call_id, decision="gateway_policy_missing",
            reason_codes=("GATEWAY_POLICY_MISSING",),
            permission_category=call.permission_category, input_label=call.input_label,
            risk_bucket="high")

    decisions: list[str] = ["gateway_allow"]
    reason_codes: list[str] = []

    # Agent identity.
    blocked_agent_states = {"agent_unknown", "agent_suspended", "agent_killed"}
    if agent is None or agent.status in blocked_agent_states:
        decisions.append("gateway_block")
        reason_codes.append("GATEWAY_AGENT_UNKNOWN")
    else:
        reason_codes.append("GATEWAY_AGENT_VERIFIED")

    # Tool attestation + signature.
    if tool is not None:
        if bool(policy.get("require_signature", True)) and tool.signature_status == "invalid":
            decisions.append("gateway_signature_invalid")
            reason_codes.append("GATEWAY_TOOL_SIGNATURE_INVALID")
        if bool(policy.get("require_attestation", True)) and attestation_valid is False:
            decisions.append("gateway_attestation_required")
            reason_codes.append("GATEWAY_TOOL_UNATTESTED")
        if tool.status in {"tool_quarantined", "tool_blocked", "tool_revoked"}:
            decisions.append("gateway_block")
            reason_codes.append("GATEWAY_MCP_TOOL_POISONING_RISK")

    # Context.
    if bool(policy.get("require_context", True)) and context is None:
        decisions.append("gateway_insufficient_context")

    # Permission risk.
    blocked_permissions = {str(p) for p in cast(
        "list[object]", policy.get("blocked_permission_categories", []))}
    if call.permission_category in blocked_permissions:
        decisions.append("gateway_block")
        reason_codes.append("GATEWAY_UNSAFE_PERMISSION")
    if call.permission_category == "secret_read":
        action = str(policy.get("secret_access", "require_approval"))
        decisions.append("gateway_block" if action == "block" else "gateway_require_approval")
        reason_codes.append("GATEWAY_SECRET_ACCESS_BLOCKED" if action == "block"
                            else "GATEWAY_UNSAFE_PERMISSION")
    elif call.permission_category in SENSITIVE_PERMISSIONS:
        decisions.append("gateway_require_approval")
        reason_codes.append("GATEWAY_UNSAFE_PERMISSION")

    # Data-flow rules.
    network_dest = call.tool_category in NETWORK_TOOL_CATEGORIES
    if call.input_label in _SECRETY_LABELS and network_dest:
        decisions.append("gateway_dataflow_blocked")
        reason_codes.append("GATEWAY_SECRET_TO_NETWORK_BLOCKED")
    if call.input_label == "customer_sensitive" and call.tool_category in {"network", "unknown"}:
        decisions.append("gateway_dataflow_blocked")
        reason_codes.append("GATEWAY_CUSTOMER_DATA_TO_PUBLIC_TOOL_BLOCKED")
    if call.input_label in _PRODUCTION_LABELS or call.permission_category in {
            "deployment_action", "release_action"}:
        decisions.append("gateway_require_approval")
        reason_codes.append("GATEWAY_PRODUCTION_ACTION_REQUIRES_APPROVAL")

    # Credential scope.
    if bool(policy.get("credential_scope_enforced", True)) and lease is not None and \
            not lease_covers(lease, call.permission_category):
        decisions.append("gateway_revoke_credential")
        reason_codes.append("GATEWAY_CREDENTIAL_SCOPE_EXCEEDED")

    decision = worst_decision(tuple(decisions))
    risk = _risk_for(decision)
    return CallDecision(
        call_id=call.call_id, decision=decision,
        reason_codes=tuple(dict.fromkeys(reason_codes)),
        permission_category=call.permission_category, input_label=call.input_label,
        risk_bucket=risk)


def _risk_for(decision: str) -> str:
    if decision in {"gateway_kill_session", "gateway_quarantine_tool", "gateway_block",
                    "gateway_dataflow_blocked", "gateway_signature_invalid"}:
        return "critical"
    if decision in {"gateway_require_approval", "gateway_revoke_credential"}:
        return "high"
    if decision in {"gateway_warn", "gateway_insufficient_context",
                    "gateway_attestation_required"}:
        return "medium"
    return "low"


@dataclass(frozen=True, slots=True)
class PolicyResult:
    decision: str
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {"decision": self.decision, "reason_codes": list(self.reason_codes)}


def explain_policy(decision: CallDecision) -> str:
    return (
        f"Policy decision for {decision.call_id}: {decision.decision}; "
        f"reasons {', '.join(decision.reason_codes) or 'none'}."
    )
