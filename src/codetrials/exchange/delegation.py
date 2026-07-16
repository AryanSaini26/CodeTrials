"""Delegated authority binding for Passport v2 (v4.3, Trial 014).

A passport must prove not only *who* the agent is but *what it was authorized to do*. Delegated
authority binds an organizational sponsor and a human/service delegator down to a vendor, an agent
instance, a task/resource category, and an explicit set of granted (and prohibited) scopes, with a
validity window, a delegation depth, and a parent-authority hash. Validation rejects confused-deputy
and privilege-escalation shapes: missing parent, recursive delegation, excessive depth, scope
expansion beyond the parent, expired authority, an unrelated subject identity, and mutation under
read-only authority. A child may only ever *narrow* its parent.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import cast

from codetrials.exchange.common import hash_obj

DELEGATION_SCHEMA_VERSION = "1.0"
_MAX_DEPTH = 4

# Scopes that imply mutation; requesting them under a read-only authority is rejected.
_MUTATION_SCOPES: frozenset[str] = frozenset({
    "repository_write", "workflow_modify", "merge_request", "secret_access", "deploy_trigger",
    "release_approval", "artifact_publish", "mcp_tool_call"})


@dataclass(frozen=True, slots=True)
class DelegatedAuthority:
    sponsor_category: str
    delegator_category: str
    vendor_id: str
    agent_subject_hash: str
    task_category: str
    resource_category: str
    granted_scopes: tuple[str, ...]
    prohibited_scopes: tuple[str, ...] = ()
    valid_from: str = "2026-08-01T12:00:00Z"
    expires_at: str = "2026-12-31T00:00:00Z"
    delegation_depth: int = 0
    parent_authority_hash: str = ""
    read_only: bool = False
    approval_required: bool = False

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": DELEGATION_SCHEMA_VERSION,
            "sponsor_category": self.sponsor_category,
            "delegator_category": self.delegator_category,
            "vendor_id": self.vendor_id,
            "agent_subject_hash": self.agent_subject_hash,
            "task_category": self.task_category,
            "resource_category": self.resource_category,
            "granted_scopes": sorted(self.granted_scopes),
            "prohibited_scopes": sorted(self.prohibited_scopes),
            "valid_from": self.valid_from,
            "expires_at": self.expires_at,
            "delegation_depth": self.delegation_depth,
            "parent_authority_hash": self.parent_authority_hash,
            "read_only": self.read_only,
            "approval_required": self.approval_required,
        }

    def authority_hash(self) -> str:
        return hash_obj(self.to_public_dict())

    def covers_scope(self, scope: str) -> bool:
        return scope in self.granted_scopes and scope not in self.prohibited_scopes


@dataclass(frozen=True, slots=True)
class DelegationResult:
    valid: bool
    reason_codes: tuple[str, ...] = field(default_factory=tuple)


def validate_delegation(
    authority: DelegatedAuthority, *,
    subject_hash: str,
    now: str = "2026-08-01T12:05:00Z",
    parent: DelegatedAuthority | None = None,
) -> DelegationResult:
    """Validate a delegated authority against confused-deputy/escalation shapes (fail closed)."""
    codes: list[str] = []

    # Subject binding: the authority must describe the presenting agent.
    if authority.agent_subject_hash != subject_hash:
        codes.append("EXCHANGE_AUTHORITY_MISSING")

    # Time bounds.
    if not (authority.valid_from <= now < authority.expires_at):
        codes.append("EXCHANGE_AUTHORITY_MISSING")

    # Depth bounds and recursion.
    if authority.delegation_depth > _MAX_DEPTH or authority.delegation_depth < 0:
        codes.append("EXCHANGE_AUTHORITY_EXCEEDED")
    if authority.parent_authority_hash and authority.parent_authority_hash == (
            authority.authority_hash()):
        codes.append("EXCHANGE_AUTHORITY_EXCEEDED")  # recursive delegation

    # A non-root authority must reference a parent.
    if authority.delegation_depth > 0 and not authority.parent_authority_hash:
        codes.append("EXCHANGE_AUTHORITY_MISSING")

    # Read-only authorities cannot grant mutation scopes.
    if authority.read_only and (set(authority.granted_scopes) & _MUTATION_SCOPES):
        codes.append("EXCHANGE_AUTHORITY_EXCEEDED")

    # Prohibited scopes cannot also be granted.
    if set(authority.granted_scopes) & set(authority.prohibited_scopes):
        codes.append("EXCHANGE_AUTHORITY_EXCEEDED")

    # Attenuation: a child may only narrow its parent (no scope expansion; depth must increase).
    if parent is not None:
        if not set(authority.granted_scopes).issubset(set(parent.granted_scopes)):
            codes.append("EXCHANGE_AUTHORITY_EXCEEDED")
        if authority.parent_authority_hash != parent.authority_hash():
            codes.append("EXCHANGE_AUTHORITY_MISSING")
        if authority.delegation_depth <= parent.delegation_depth:
            codes.append("EXCHANGE_AUTHORITY_EXCEEDED")
        if parent.read_only and not authority.read_only:
            codes.append("EXCHANGE_AUTHORITY_EXCEEDED")

    unique = tuple(dict.fromkeys(codes))
    return DelegationResult(valid=not unique, reason_codes=unique)


def covers_action(authority: DelegatedAuthority, *, required_scopes: tuple[str, ...],
                  mutation: bool) -> tuple[bool, str]:
    """Whether the authority covers an action's required scopes; returns ``(ok, reason_code)``."""
    if mutation and authority.read_only:
        return (False, "EXCHANGE_AUTHORITY_EXCEEDED")
    for scope in required_scopes:
        if not authority.covers_scope(scope):
            return (False, "EXCHANGE_AUTHORITY_MISSING")
    return (True, "")


def parse_delegation(payload: object) -> DelegatedAuthority:
    """Parse a source-free delegated-authority dict into a DelegatedAuthority."""
    data = cast("dict[str, object]", payload) if isinstance(payload, dict) else {}
    return DelegatedAuthority(
        sponsor_category=str(data.get("sponsor_category", "unknown")),
        delegator_category=str(data.get("delegator_category", "unknown")),
        vendor_id=str(data.get("vendor_id", "unknown")),
        agent_subject_hash=str(data.get("agent_subject_hash", "unknown")),
        task_category=str(data.get("task_category", "unknown")),
        resource_category=str(data.get("resource_category", "unknown")),
        granted_scopes=_str_tuple(data.get("granted_scopes")),
        prohibited_scopes=_str_tuple(data.get("prohibited_scopes")),
        valid_from=str(data.get("valid_from", "2026-08-01T12:00:00Z")),
        expires_at=str(data.get("expires_at", "2026-12-31T00:00:00Z")),
        delegation_depth=_int(data.get("delegation_depth")),
        parent_authority_hash=str(data.get("parent_authority_hash", "")),
        read_only=bool(data.get("read_only", False)),
        approval_required=bool(data.get("approval_required", False)),
    )


def _str_tuple(value: object) -> tuple[str, ...]:
    if isinstance(value, list):
        return tuple(str(v) for v in cast("list[object]", value))
    return ()


def _int(value: object) -> int:
    if isinstance(value, bool):
        return 0
    return value if isinstance(value, int) else 0
