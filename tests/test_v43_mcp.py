# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportCallIssue=false, reportOperatorIssue=false
"""v4.3 Phase 4: MCP normalizer, tool policy, enterprise-managed compat, middleware, fixtures."""

from __future__ import annotations

import pytest

from codetrials.exchange import evidence_manifest, issuers, passport_v2, signing
from codetrials.exchange import policy_v2 as pol
from codetrials.exchange import trust_bundle as tb
from codetrials.exchange.common import hash_obj
from codetrials.exchange.delegation import DelegatedAuthority
from codetrials.exchange.evidence_manifest import EvidenceEntry
from codetrials.exchange.mcp_adapter import (
    McpAuthContext,
    classify_tool,
    enforce_mcp_tool,
    map_tool_to_profile,
    mcp_admit,
    normalize_mcp_context,
)
from codetrials.exchange.privacy import assert_exchange_public_artifact
from codetrials.exchange.replay import ReplayLedger

_ISSUER = "vendor-a"
_AUDIENCE = "enterprise-mcp"


def _signer():
    return signing.dev_signer(bytes(range(32)))


def _manifest():
    return evidence_manifest.build_manifest([
        EvidenceEntry("identity", "sha256:id", freshness_status="fresh"),
        EvidenceEntry("mcp_trust", "sha256:mcp", freshness_status="fresh"),
    ])


def _authority():
    return DelegatedAuthority(
        sponsor_category="organization", delegator_category="service", vendor_id=_ISSUER,
        agent_subject_hash="sha256:agent", task_category="tooling", resource_category="mcp_tool",
        granted_scopes=("mcp_tool_call",))


def _passport(signer, profiles=("mcp_read_only_tool",)):
    return passport_v2.mint_passport(passport_v2.PassportSpec(
        passport_id="p-1", issuer_id=_ISSUER,
        subject=passport_v2.PassportSubject("sha256:agent", "coding_agent", "sha256:rel"),
        authority=_authority(), evidence_manifest=_manifest(), assurance_profiles=profiles,
        objective_statuses={"x": "met"}), signer)


def _bundle(signer):
    metadata = issuers.build_issuer_metadata(
        issuer_id=_ISSUER, display_category="vendor", provider=signer)
    return tb.import_issuer(tb.TrustBundle(bundle_id="ent-1"), metadata)


def _context(**over) -> McpAuthContext:
    base = {
        "transport": "streamable_http", "authz_mode": "enterprise_managed",
        "subject_category": "service_agent", "authz_issuer": "enterprise-idp",
        "audience": _AUDIENCE, "scopes": ("mcp:read",), "tool_category": "read_only_metadata",
        "requested_operation": "read", "authz_status": "verified", "enterprise_managed": True,
    }
    base.update(over)
    return McpAuthContext(**base)


def test_normalizer_rejects_raw_tokens() -> None:
    with pytest.raises(ValueError):
        normalize_mcp_context({"access_token": "eyJ...", "tool_category": "read_only_metadata"})
    with pytest.raises(ValueError):
        normalize_mcp_context({"tool_argument": "secret", "audience": "x"})
    ctx = normalize_mcp_context({
        "transport": "stdio", "tool_category": "read_only_metadata", "authz_status": "verified"})
    assert ctx.tool_category == "read_only_metadata"
    assert_exchange_public_artifact(ctx.to_public_dict(), source="mcp-ctx.json")


def test_tool_classification_is_conservative() -> None:
    assert classify_tool({"category": "read_only_metadata"}) == "read_only_metadata"
    assert classify_tool({"category": "mystery"}) == "unknown"
    assert classify_tool("not a dict") == "unknown"
    # Unknown tools require the mutating profile, not read-only.
    assert map_tool_to_profile("unknown", "read") == "mcp_mutating_tool"
    assert map_tool_to_profile("read_only_metadata", "read") == "mcp_read_only_tool"
    assert map_tool_to_profile("credential_related", "read") == "mcp_sensitive_data_tool"


def _admit(context, signer, profiles=("mcp_read_only_tool",), policy=None):
    policy = policy or pol.default_policy_v2(_AUDIENCE, _ISSUER)
    return mcp_admit(
        context, passport_envelope=_passport(signer, profiles), bundle=_bundle(signer),
        policy=policy, authority=_authority(), manifest=_manifest(), issuer_id=_ISSUER,
        key_id=signer.key_id(), enterprise_signer=signer,
        resource_hash=hash_obj({"mcp_tool": context.tool_category}))


def test_read_only_admits_and_issues_permit() -> None:
    signer = _signer()
    result = _admit(_context(), signer)
    assert result.decision == "admit", result.reason_codes
    assert result.permit is not None
    assert result.receipt is not None
    assert_exchange_public_artifact(result.to_public_dict(), source="mcp-enforce.json")


def test_enterprise_authz_must_pass_first() -> None:
    signer = _signer()
    # A valid passport cannot rescue a failed OAuth/enterprise authorization.
    result = _admit(_context(authz_status="failed"), signer)
    assert result.decision == "refuse"
    assert "EXCHANGE_AUTHORITY_MISSING" in result.reason_codes


def test_mutating_tool_needs_stronger_profile() -> None:
    signer = _signer()
    # Passport supports only read-only; a mutating tool request is refused/approval.
    result = _admit(
        _context(tool_category="write_mutation", requested_operation="mutate"),
        signer, profiles=("mcp_read_only_tool",))
    assert result.decision in ("refuse", "approval_required", "insufficient_evidence")
    assert result.decision != "admit"


def test_gateway_bypass_is_detected() -> None:
    signer = _signer()
    result = _admit(_context(), signer)
    verifier = signer.verifier_only()
    resource_hash = hash_obj({"mcp_tool": "read_only_metadata"})
    # No permit presented at the protected boundary.
    ok, codes = enforce_mcp_tool(
        result, None, verifier, audience=_AUDIENCE, resource_hash=resource_hash)
    assert not ok and "EXCHANGE_BYPASS_DETECTED" in codes
    # A valid permit passes and is single-use.
    ledger = ReplayLedger()
    ok2, _ = enforce_mcp_tool(
        result, result.permit, verifier, audience=_AUDIENCE, resource_hash=resource_hash,
        replay_ledger=ledger)
    assert ok2
    ok3, codes3 = enforce_mcp_tool(
        result, result.permit, verifier, audience=_AUDIENCE, resource_hash=resource_hash,
        replay_ledger=ledger)
    assert not ok3 and "EXCHANGE_PERMIT_REPLAY" in codes3


def test_mcp_attack_matrix() -> None:
    signer = _signer()
    # Unauthorized identity + valid passport -> refuse.
    assert _admit(_context(authz_status="missing"), signer).decision == "refuse"
    # Unknown tool cannot ride the read-only profile.
    unknown = _admit(_context(tool_category="unknown", requested_operation="read"), signer)
    assert unknown.decision != "admit"
    # Malformed authorization context normalizes to missing authz.
    ctx = normalize_mcp_context({"transport": "stdio"})
    assert ctx.authz_status == "missing"
