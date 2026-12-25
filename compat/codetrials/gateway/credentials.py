"""Just-in-time credential broker (Phase 10).

Plans, issues (fixture-only), revokes, and expires scoped credential leases. **Secret values are
never generated, stored, or emitted** — a lease is a scope of permission categories, a TTL bucket,
and hashes. Scope is derived from the agent, tool, and context; sensitive scopes require approval.
Public-safe: scope categories, TTL buckets, states, and hashes.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import cast

from codetrials.gateway.agents import AgentIdentity
from codetrials.gateway.common import make_id, sha
from codetrials.gateway.context import GatewayContext
from codetrials.gateway.reasons import SENSITIVE_PERMISSIONS
from codetrials.gateway.tools import GatewayTool


@dataclass(frozen=True, slots=True)
class CredentialPlan:
    credential_plan_id: str
    agent_id: str
    tool_id: str
    scope_categories: tuple[str, ...]
    denied_scope_categories: tuple[str, ...]
    ttl_bucket: str
    requires_approval: bool
    decision: str
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "credential_plan_id": self.credential_plan_id,
            "agent_id": self.agent_id,
            "tool_id": self.tool_id,
            "scope_categories": list(self.scope_categories),
            "denied_scope_categories": list(self.denied_scope_categories),
            "ttl_bucket": self.ttl_bucket,
            "requires_approval": self.requires_approval,
            "decision": self.decision,
            "reason_codes": list(self.reason_codes),
        }


def plan_credentials(
    agent: AgentIdentity, tool: GatewayTool, context: GatewayContext,
) -> CredentialPlan:
    reason_codes: list[str] = []
    scope: list[str] = []
    denied: list[str] = []
    for permission in tool.permission_categories or ("unknown",):
        if permission in SENSITIVE_PERMISSIONS and context.is_sensitive():
            denied.append(permission)
        else:
            scope.append(permission)

    requires_approval = bool(denied) or any(
        p in SENSITIVE_PERMISSIONS for p in scope)
    if agent.status in {"agent_suspended", "agent_killed", "agent_unknown"}:
        decision = "credential_denied"
        reason_codes.append("GATEWAY_AGENT_UNKNOWN")
    elif tool.status in {"tool_quarantined", "tool_blocked", "tool_revoked"}:
        decision = "credential_denied"
        reason_codes.append("GATEWAY_MCP_TOOL_POISONING_RISK")
    elif requires_approval:
        decision = "credential_plan_created"
        reason_codes.append("GATEWAY_UNSAFE_PERMISSION")
    else:
        decision = "credential_plan_created"

    ttl = "short" if context.is_sensitive() else "medium"
    return CredentialPlan(
        credential_plan_id=make_id("ctcredplan", [agent.agent_id, tool.tool_id]),
        agent_id=agent.agent_id, tool_id=tool.tool_id,
        scope_categories=tuple(dict.fromkeys(scope)),
        denied_scope_categories=tuple(dict.fromkeys(denied)),
        ttl_bucket=ttl, requires_approval=requires_approval,
        decision=decision, reason_codes=tuple(dict.fromkeys(reason_codes)))


@dataclass(frozen=True, slots=True)
class CredentialLease:
    lease_id: str
    credential_plan_id: str
    agent_id: str
    tool_id: str
    scope_categories: tuple[str, ...]
    ttl_bucket: str
    lease_secret_hash: str  # hash of a fixture token; the raw token is never stored
    status: str
    issued_at: str

    def to_dict(self) -> dict[str, object]:
        return {
            "lease_id": self.lease_id,
            "credential_plan_id": self.credential_plan_id,
            "agent_id": self.agent_id,
            "tool_id": self.tool_id,
            "scope_categories": list(self.scope_categories),
            "ttl_bucket": self.ttl_bucket,
            "lease_secret_hash": self.lease_secret_hash,
            "status": self.status,
            "issued_at": self.issued_at,
        }


class CredentialError(ValueError):
    pass


def issue_credentials(plan: CredentialPlan, *, mode: str = "fixture") -> CredentialLease:
    if mode != "fixture":
        raise CredentialError("only fixture credential mode is supported")
    if plan.decision == "credential_denied":
        raise CredentialError("credential plan was denied")
    # A fixture token is derived deterministically and only its hash is retained.
    fixture_token = f"fixture:{plan.credential_plan_id}:{plan.ttl_bucket}"
    return CredentialLease(
        lease_id=make_id("ctlease", [plan.credential_plan_id, "fixture"]),
        credential_plan_id=plan.credential_plan_id,
        agent_id=plan.agent_id, tool_id=plan.tool_id,
        scope_categories=plan.scope_categories, ttl_bucket=plan.ttl_bucket,
        lease_secret_hash=sha(fixture_token), status="credential_issued",
        issued_at=datetime.now(UTC).isoformat())


def revoke_lease(lease: CredentialLease, *, confirm: bool = False) -> CredentialLease:
    if not confirm:
        raise CredentialError("credential revoke requires --confirm")
    return replace(lease, status="credential_revoked")


def lease_covers(lease: CredentialLease, permission_category: str) -> bool:
    return permission_category in lease.scope_categories


def credential_plan_from_dict(raw: dict[str, object]) -> CredentialPlan:
    def _tup(key: str) -> tuple[str, ...]:
        return tuple(str(x) for x in cast("list[object]", raw.get(key, [])))

    return CredentialPlan(
        credential_plan_id=str(raw.get("credential_plan_id", "")),
        agent_id=str(raw.get("agent_id", "")),
        tool_id=str(raw.get("tool_id", "")),
        scope_categories=_tup("scope_categories"),
        denied_scope_categories=_tup("denied_scope_categories"),
        ttl_bucket=str(raw.get("ttl_bucket", "unknown")),
        requires_approval=bool(raw.get("requires_approval", False)),
        decision=str(raw.get("decision", "credential_unknown")),
        reason_codes=_tup("reason_codes"),
    )


def credential_lease_from_dict(raw: dict[str, object]) -> CredentialLease:
    return CredentialLease(
        lease_id=str(raw.get("lease_id", "")),
        credential_plan_id=str(raw.get("credential_plan_id", "")),
        agent_id=str(raw.get("agent_id", "")),
        tool_id=str(raw.get("tool_id", "")),
        scope_categories=tuple(str(x) for x in cast("list[object]",
                                                    raw.get("scope_categories", []))),
        ttl_bucket=str(raw.get("ttl_bucket", "unknown")),
        lease_secret_hash=str(raw.get("lease_secret_hash", "")),
        status=str(raw.get("status", "credential_unknown")),
        issued_at=str(raw.get("issued_at", "")),
    )


def explain_lease(lease: CredentialLease) -> str:
    return (
        f"Lease {lease.lease_id} for {lease.tool_id}: scope {', '.join(lease.scope_categories)}; "
        f"ttl {lease.ttl_bucket}; status {lease.status}."
    )
