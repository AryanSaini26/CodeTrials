"""Delegated authority verification (Trials 013-016).

Determines what the agent was actually authorized to do by normalizing external authority (OAuth
scopes, external grants, capability tokens, MCP authorization, CodeTrials identity envelopes) into a
source-free authority envelope, validating the delegation chain, and enforcing capability
attenuation (a child may receive fewer rights than its parent, never more). CodeTrials verifies
authority; it does not issue it or replace OAuth. Fails closed on any error.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.exchange.reasons import (
    AUTHORITY_FORMATS,
    CAPABILITY_CATEGORIES,
    DELEGATION_DEPTH_BUCKETS,
    RESOURCE_SCOPE_BUCKETS,
)

_MAX_DEPTH = 4


@dataclass(frozen=True, slots=True)
class AuthorityEnvelope:
    principal_category: str
    agent_subject_hash: str
    capability_categories: tuple[str, ...]
    resource_scope_bucket: str
    delegation_depth_bucket: str
    revocation_status: str
    authority_status: str
    reason_codes: tuple[str, ...]

    def to_public_dict(self) -> dict[str, object]:
        return {
            "principal_category": self.principal_category,
            "agent_subject_hash": self.agent_subject_hash,
            "capability_categories": list(self.capability_categories),
            "resource_scope_bucket": self.resource_scope_bucket,
            "delegation_depth_bucket": self.delegation_depth_bucket,
            "revocation_status": self.revocation_status,
            "authority_status": self.authority_status,
            "reason_codes": list(self.reason_codes),
        }


def _get(payload: object, key: str, default: str = "") -> str:
    if isinstance(payload, dict):
        value = cast("dict[str, object]", payload).get(key)
        if value is not None and not isinstance(value, (dict, list)):
            return str(value)
    return default


def _caps(payload: object, key: str) -> tuple[str, ...]:
    if isinstance(payload, dict):
        raw = cast("dict[str, object]", payload).get(key)
        if isinstance(raw, list):
            return tuple(str(c) for c in cast("list[object]", raw)
                        if str(c) in CAPABILITY_CATEGORIES)
    return ()


def normalize_authority(
    authority: object, *, now: str = "2026-08-01T12:05:00Z",
) -> AuthorityEnvelope:
    """Normalize external authority into a source-free authority envelope. Fails closed."""
    authority_format = _get(authority, "authority_format", "unknown")
    subject = _get(authority, "agent_subject_hash", "unknown")
    reason_codes: list[str] = []

    def _fail(*codes: str, status: str = "insufficient") -> AuthorityEnvelope:
        return AuthorityEnvelope(
            principal_category=_get(authority, "principal_category", "unknown"),
            agent_subject_hash=subject, capability_categories=(),
            resource_scope_bucket="unknown", delegation_depth_bucket="unknown",
            revocation_status=_get(authority, "revocation_status", "unknown"),
            authority_status=status, reason_codes=tuple(codes))

    if authority_format not in AUTHORITY_FORMATS or not isinstance(authority, dict):
        return _fail("EXCHANGE_AUTHORITY_INSUFFICIENT")
    data: dict[str, object] = cast("dict[str, object]", authority)
    expires_at = _get(data, "expires_at", "9999-12-31T00:00:00Z")
    if now >= expires_at:
        return _fail("EXCHANGE_AUTHORITY_INSUFFICIENT", status="expired")
    if _get(data, "revocation_status", "active") != "active":
        return _fail("EXCHANGE_AUTHORITY_INSUFFICIENT", status="revoked")

    depth = _get(data, "delegation_depth_bucket", "direct")
    depth = depth if depth in DELEGATION_DEPTH_BUCKETS else "unknown"
    if depth == "excessive":
        return _fail("EXCHANGE_AUTHORITY_INSUFFICIENT")
    scope = _get(data, "resource_scope_bucket", "unknown")
    scope = scope if scope in RESOURCE_SCOPE_BUCKETS else "unknown"

    chain = validate_chain(data)
    if not chain["valid"]:
        return _fail(*cast("list[str]", chain["reason_codes"]))

    reason_codes.append("EXCHANGE_AUTHORITY_VALID")
    return AuthorityEnvelope(
        principal_category=_get(data, "principal_category", "organization"),
        agent_subject_hash=subject,
        capability_categories=_caps(data, "capability_categories"),
        resource_scope_bucket=scope, delegation_depth_bucket=depth,
        revocation_status="active", authority_status="valid",
        reason_codes=tuple(reason_codes))


def validate_chain(authority: object) -> dict[str, object]:
    """Validate a delegation chain: no broken link, no scope expansion, depth within bounds."""
    errors: list[str] = []
    chain = _chain(authority)
    subject = _get(authority, "agent_subject_hash")
    if len(chain) > _MAX_DEPTH:
        errors.append("EXCHANGE_AUTHORITY_INSUFFICIENT")  # excessive delegation depth
    parent_caps: set[str] | None = None
    for index, link in enumerate(chain):
        link_caps = set(_caps(link, "capability_categories"))
        if parent_caps is not None and not link_caps.issubset(parent_caps):
            errors.append("EXCHANGE_AUTHORITY_INSUFFICIENT")  # scope expansion in delegation
            break
        parent_caps = link_caps if parent_caps is None else (parent_caps & link_caps)
        # Delegation link continuity: each child references the previous subject.
        if index > 0:
            expected_parent = _get(chain[index - 1], "agent_subject_hash")
            declared_parent = _get(link, "parent_subject_hash")
            if declared_parent and declared_parent != expected_parent:
                errors.append("EXCHANGE_AUTHORITY_INSUFFICIENT")  # subject mismatch
                break
    if chain and _get(chain[-1], "agent_subject_hash", subject) != subject and subject:
        # leaf subject must match the presenting agent
        errors.append("EXCHANGE_AUTHORITY_INSUFFICIENT")
    ok = not errors
    return {
        "valid": ok,
        "reason_codes": sorted(set(errors)) if errors else ["EXCHANGE_AUTHORITY_VALID"],
    }


def attenuate(
    parent_capabilities: tuple[str, ...], requested_capabilities: tuple[str, ...],
) -> tuple[str, ...]:
    """Return the attenuated capability set: a child may never receive more than its parent."""
    allowed = set(parent_capabilities)
    return tuple(c for c in requested_capabilities if c in allowed)


def covers_capability(envelope: AuthorityEnvelope, capability: str) -> bool:
    """Whether the authority envelope covers the requested capability."""
    return capability in envelope.capability_categories


def _chain(authority: object) -> list[dict[str, object]]:
    if isinstance(authority, dict):
        raw = cast("dict[str, object]", authority).get("delegation_chain")
        if isinstance(raw, list):
            links = [cast("dict[str, object]", link) for link in cast("list[object]", raw)
                     if isinstance(link, dict)]
            if links:
                return links
        # No explicit chain: treat the authority itself as a single direct link.
        return [cast("dict[str, object]", authority)]
    return []
