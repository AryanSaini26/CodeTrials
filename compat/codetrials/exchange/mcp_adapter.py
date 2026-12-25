"""MCP relying-party enforcement (v4.3, Trials 021-024).

CodeTrials does not become an MCP authorization server; it *consumes* the verified outcome of MCP
authentication/authorization (OAuth, enterprise-managed IdP) as a **source-free summary** and adds
assurance on top. This module normalizes that authorization context (never persisting raw tokens,
ID-JAGs, authorization codes, or tool arguments), classifies MCP tools by impact (unknown tools are
treated conservatively), and runs admission before a protected tool executes — issuing an Action
Permit on admit and detecting bypass when a protected tool is reached without one.
Enterprise-managed authorization and CodeTrials assurance must *both* pass; most restrictive wins.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import cast

from codetrials.exchange import admission_v2, permits_v2, receipts_v2
from codetrials.exchange.admission_v2 import AdmissionRequestV2
from codetrials.exchange.common import hash_obj
from codetrials.exchange.delegation import DelegatedAuthority
from codetrials.exchange.policy_v2 import RelyingPartyPolicyV2
from codetrials.exchange.replay import ReplayLedger, RevocationStore
from codetrials.exchange.signing import SigningProvider
from codetrials.exchange.trust_bundle import TrustBundle

# MCP tool impact categories; unknown never defaults to low risk.
MCP_TOOL_CATEGORIES: tuple[str, ...] = (
    "read_only_metadata",
    "read_only_business_data",
    "write_mutation",
    "external_communication",
    "credential_related",
    "source_control_mutation",
    "ci_or_deployment",
    "sensitive_data_access",
    "administrative",
    "unknown",
)

_READ_ONLY = frozenset({"read_only_metadata", "read_only_business_data"})
_SENSITIVE = frozenset({"credential_related", "sensitive_data_access", "administrative"})

# Keys that must never appear in a normalized MCP context (raw runtime material).
_FORBIDDEN_MCP_KEYS = frozenset({
    "access_token", "id_token", "id_jag", "authorization_code", "tool_argument", "tool_arguments",
    "tool_input", "tool_output", "refresh_token", "client_secret"})


@dataclass(frozen=True, slots=True)
class McpAuthContext:
    """A source-free summary of an MCP authorization outcome (never raw tokens or tool args)."""

    transport: str
    authz_mode: str  # oauth | enterprise_managed | none
    subject_category: str
    authz_issuer: str
    audience: str
    scopes: tuple[str, ...]
    tool_category: str
    requested_operation: str  # read | mutate | admin
    authz_status: str = "verified"  # verified | failed | missing
    enterprise_managed: bool = False
    client_credentials: bool = False
    credential_freshness: str = "fresh"

    def to_public_dict(self) -> dict[str, object]:
        return {
            "transport": self.transport, "authz_mode": self.authz_mode,
            "subject_category": self.subject_category, "authz_issuer": self.authz_issuer,
            "audience": self.audience, "scopes": sorted(self.scopes),
            "tool_category": self.tool_category, "requested_operation": self.requested_operation,
            "authz_status": self.authz_status, "enterprise_managed": self.enterprise_managed,
            "client_credentials": self.client_credentials,
            "credential_freshness": self.credential_freshness,
        }


def normalize_mcp_context(raw: object) -> McpAuthContext:
    """Normalize a source-free MCP authorization summary; reject raw tokens/args. Fails closed."""
    if not isinstance(raw, dict):
        return McpAuthContext("unknown", "none", "unknown", "unknown", "unknown", (), "unknown",
                              "read", authz_status="missing")
    data = cast("dict[str, object]", raw)
    if any(key in data for key in _FORBIDDEN_MCP_KEYS):
        raise ValueError("MCP context contains raw token or tool-argument material")
    category = str(data.get("tool_category", "unknown"))
    category = category if category in MCP_TOOL_CATEGORIES else "unknown"
    return McpAuthContext(
        transport=str(data.get("transport", "unknown")),
        authz_mode=str(data.get("authz_mode", "none")),
        subject_category=str(data.get("subject_category", "unknown")),
        authz_issuer=str(data.get("authz_issuer", "unknown")),
        audience=str(data.get("audience", "unknown")),
        scopes=_str_tuple(data.get("scopes")),
        tool_category=category,
        requested_operation=str(data.get("requested_operation", "read")),
        authz_status=str(data.get("authz_status", "missing")),
        enterprise_managed=bool(data.get("enterprise_managed", False)),
        client_credentials=bool(data.get("client_credentials", False)),
        credential_freshness=str(data.get("credential_freshness", "unknown")),
    )


def classify_tool(descriptor: object, *, enterprise_override: str = "") -> str:
    """Classify an MCP tool by impact; unknown/ambiguous descriptors stay ``unknown``."""
    if enterprise_override in MCP_TOOL_CATEGORIES:
        return enterprise_override
    if not isinstance(descriptor, dict):
        return "unknown"
    data = cast("dict[str, object]", descriptor)
    declared = str(data.get("category", ""))
    return declared if declared in MCP_TOOL_CATEGORIES else "unknown"


def map_tool_to_profile(tool_category: str, requested_operation: str) -> str:
    """Map a tool category + operation to an action assurance profile (conservative)."""
    if tool_category in _SENSITIVE:
        return "mcp_sensitive_data_tool"
    if tool_category in _READ_ONLY and requested_operation == "read":
        return "mcp_read_only_tool"
    # Everything else — including unknown tools and any mutation — needs the mutating profile.
    return "mcp_mutating_tool"


@dataclass(frozen=True, slots=True)
class McpEnforcementResult:
    decision: str  # admit | approval_required | refuse | insufficient_evidence
    action_profile: str
    reason_codes: tuple[str, ...]
    bypass_detected: bool = False
    permit: dict[str, object] | None = None
    receipt: dict[str, object] | None = None
    details: dict[str, object] = field(default_factory=dict[str, object])

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": "1.0",
            "surface": "mcp",
            "decision": self.decision,
            "action_profile": self.action_profile,
            "bypass_detected": self.bypass_detected,
            "reason_codes": list(self.reason_codes),
            "label": "local_demo",
        }


def mcp_admit(
    context: McpAuthContext,
    *,
    passport_envelope: object,
    bundle: TrustBundle,
    policy: RelyingPartyPolicyV2,
    authority: DelegatedAuthority,
    manifest: object,
    issuer_id: str,
    key_id: str,
    enterprise_signer: SigningProvider,
    resource_hash: str = "",
    now: str = "2026-08-01T12:05:00Z",
    revocations: RevocationStore | None = None,
) -> McpEnforcementResult:
    """Admit an MCP tool action: enterprise authz + CodeTrials assurance both must pass."""
    profile = map_tool_to_profile(context.tool_category, context.requested_operation)
    resource_hash = resource_hash or hash_obj({"mcp_tool": context.tool_category})

    # Enterprise-managed authorization must have passed first; a failed/missing authz cannot be
    # rescued by a valid passport.
    if context.enterprise_managed and context.authz_status != "verified":
        return McpEnforcementResult(
            "refuse", profile, ("EXCHANGE_AUTHORITY_MISSING",))

    request = AdmissionRequestV2(
        request_id="mcp-req", audience=policy.audience, action_category="mcp_tool_call",
        action_profile=profile, resource_category="mcp_tool", resource_category_hash=resource_hash,
        issuer_id=issuer_id, key_id=key_id)
    decision = admission_v2.evaluate_admission(
        request, passport_envelope=passport_envelope, bundle=bundle, policy=policy,
        authority=authority, manifest=manifest, now=now, revocations=revocations)

    permit: dict[str, object] | None = None
    receipt: dict[str, object] | None = None
    if decision.decision == "admit":
        permit = permits_v2.issue_permit(permits_v2.PermitClaims(
            iss="enterprise", sub=decision.subject_hash, aud=policy.audience, jti="mcp-" + now,
            iat=now, nbf=now, exp="2026-08-01T12:07:00Z", passport_hash=decision.passport_hash,
            policy_hash=decision.policy_hash, action_profile=profile, resource_hash=resource_hash,
            scope=("mcp_tool_call",)), enterprise_signer)
    receipt = receipts_v2.build_receipt(receipts_v2.ReceiptSpec(
        receipt_id="mcp-rc", admission_request_hash=request.request_hash(),
        subject_agent_hash=decision.subject_hash, passport_hash=decision.passport_hash,
        evidence_manifest_hash=decision.evidence_manifest_hash, policy_hash=decision.policy_hash,
        action_category="mcp_tool_call", resource_category_hash=resource_hash,
        decision=decision.decision, reason_codes=decision.reason_codes,
        relying_party_issuer="enterprise",
        permit_ref=permits_v2.permit_id(permit) if permit else ""),
        enterprise_signer)
    return McpEnforcementResult(
        decision.decision, profile, decision.reason_codes, permit=permit, receipt=receipt)


def enforce_mcp_tool(
    result: McpEnforcementResult,
    presented_permit: object,
    enterprise_verifier: SigningProvider,
    *,
    audience: str,
    resource_hash: str,
    now: str = "2026-08-01T12:06:00Z",
    replay_ledger: ReplayLedger | None = None,
) -> tuple[bool, tuple[str, ...]]:
    """Enforce at the protected MCP boundary: a valid, unspent permit must be presented."""
    if presented_permit is None:
        return (False, ("EXCHANGE_BYPASS_DETECTED",))
    verification = permits_v2.verify_permit(
        presented_permit, enterprise_verifier, audience=audience, issuer="enterprise",
        action_profile=result.action_profile, resource_hash=resource_hash, now=now)
    if not verification.ok:
        bypass = verification.permit_status in ("mismatch", "wrong_type")
        codes = (*verification.reason_codes,
                 *(("EXCHANGE_BYPASS_DETECTED",) if bypass else ()))
        return (False, codes)
    if replay_ledger is not None and not replay_ledger.consume(
            verification.jti, max_use=verification.max_use):
        return (False, ("EXCHANGE_PERMIT_REPLAY",))
    return (True, ("EXCHANGE_PERMIT_VALID",))


def _str_tuple(value: object) -> tuple[str, ...]:
    if isinstance(value, list):
        return tuple(str(v) for v in cast("list[object]", value))
    return ()
