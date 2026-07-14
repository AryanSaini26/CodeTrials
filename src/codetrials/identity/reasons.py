"""Agent Identity Fabric decision states and canonical vocabularies (v3.6).

Reuses every other area's reason codes and adds identity/authorization lifecycle states, the
recommendation states, and the ``IDENTITY_*`` reason codes. Public-safe: codes, categories, and
buckets only.
"""

from __future__ import annotations

from dataclasses import dataclass

# Identity policy decision states.
IDENTITY_STATES: tuple[str, ...] = (
    "identity_trusted",
    "identity_warn",
    "identity_requires_approval",
    "identity_block",
    "identity_insufficient_evidence",
    "identity_invalid",
    "identity_proof_valid",
    "identity_proof_invalid",
)

# Authorization recommendation states (the human-facing verdict).
RECOMMENDATION_STATES: tuple[str, ...] = (
    "allow_with_evidence",
    "require_human_approval",
    "deny_until_fixed",
    "revoke_or_rotate",
    "insufficient_evidence",
)

# recommendation -> policy decision state.
RECOMMENDATION_TO_STATE: dict[str, str] = {
    "allow_with_evidence": "identity_trusted",
    "require_human_approval": "identity_requires_approval",
    "deny_until_fixed": "identity_block",
    "revoke_or_rotate": "identity_block",
    "insufficient_evidence": "identity_insufficient_evidence",
}

# Category vocabularies (public-safe; never real identifiers).
AGENT_CATEGORIES: tuple[str, ...] = (
    "claude_code", "codex", "cursor", "copilot", "devin", "openhands", "internal", "custom",
    "unknown",
)
PROVIDER_CATEGORIES: tuple[str, ...] = (
    "anthropic", "openai", "google", "internal", "self_hosted", "other", "unknown",
)
RUNTIME_CATEGORIES: tuple[str, ...] = (
    "cli", "ci", "ide", "service", "container", "unknown",
)
OWNER_CATEGORIES: tuple[str, ...] = (
    "platform_team", "security_team", "individual_engineer", "shared_service", "unknown",
)
DELEGATOR_CATEGORIES: tuple[str, ...] = (
    "human_owner", "platform_service", "parent_agent", "ci_system", "unknown",
)
CLAIM_TYPE_CATEGORIES: tuple[str, ...] = (
    "oidc", "workload_identity", "attestation", "self_declared", "unknown",
)
DELEGATION_TYPE_CATEGORIES: tuple[str, ...] = (
    "direct", "sub_delegation", "service_account", "recursive", "unknown",
)

# Scope risk categories.
SCOPE_RISK_CATEGORIES: tuple[str, ...] = (
    "overbroad_tool_scope",
    "overbroad_mcp_scope",
    "overbroad_github_scope",
    "overbroad_ci_scope",
    "overbroad_credential_scope",
    "secret_adjacent_scope",
    "write_access_without_review",
    "network_access_without_boundary",
    "unknown_scope_risk",
)

# Revocation plan actions.
REVOCATION_ACTIONS: tuple[str, ...] = (
    "review_required",
    "rotate_credential",
    "reduce_scope",
    "expire_authorization",
    "disable_agent",
    "remove_mcp_tool_access",
    "remove_github_write_access",
    "remove_ci_write_access",
    "manual_security_review",
)

# Feed targets.
FEED_TARGETS: tuple[str, ...] = (
    "gateway", "mcp-trust", "change", "live", "trust", "adr", "agentops", "workgraph",
)

# Buckets (never numeric precision).
RISK_BUCKETS: tuple[str, ...] = ("low", "medium", "high", "critical", "unknown")
SCOPE_BUCKETS: tuple[str, ...] = ("none", "read_only", "write_limited", "broad", "admin_like",
                                  "unknown")
TIME_WINDOW_BUCKETS: tuple[str, ...] = ("short", "medium", "long", "unbounded", "unknown")
FRESHNESS_BUCKETS: tuple[str, ...] = ("fresh", "current", "stale", "expired", "unknown")
APPROVAL_BUCKETS: tuple[str, ...] = ("approved", "pending", "missing", "revoked", "unknown")
VALIDITY_BUCKETS: tuple[str, ...] = ("valid", "expired", "orphaned", "persistent", "unknown")
COUNT_BUCKETS: tuple[str, ...] = ("none", "few", "several", "many", "unknown")
PROOF_STATUSES: tuple[str, ...] = ("valid", "invalid", "missing", "unknown")
CONFIDENCE_BUCKETS: tuple[str, ...] = ("low", "medium", "high")
SEVERITIES: tuple[str, ...] = ("info", "low", "medium", "high", "critical")


@dataclass(frozen=True, slots=True)
class IdentityReasonCode:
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


IDENTITY_REASON_CODES: tuple[IdentityReasonCode, ...] = (
    IdentityReasonCode("IDENTITY_INIT_READY", "info", "identity_warn",
                       "The identity workspace was initialized."),
    IdentityReasonCode("IDENTITY_REGISTRY_READY", "info", "identity_warn",
                       "The source-free agent registry was ingested."),
    IdentityReasonCode("IDENTITY_REGISTRY_INVALID", "high", "identity_invalid",
                       "The agent registry failed validation."),
    IdentityReasonCode("IDENTITY_CLAIM_READY", "info", "identity_warn",
                       "Identity claims were ingested."),
    IdentityReasonCode("IDENTITY_CLAIM_INVALID", "high", "identity_invalid",
                       "An identity claim failed validation."),
    IdentityReasonCode("DELEGATION_CHAIN_READY", "info", "identity_warn",
                       "The delegation chain was ingested."),
    IdentityReasonCode("DELEGATION_CHAIN_INVALID", "high", "identity_invalid",
                       "The delegation chain failed validation."),
    IdentityReasonCode("AUTHORIZATION_ENVELOPE_READY", "info", "identity_warn",
                       "The authorization envelope was built."),
    IdentityReasonCode("AUTHORIZATION_ENVELOPE_INVALID", "high", "identity_invalid",
                       "The authorization envelope failed validation."),
    IdentityReasonCode("IDENTITY_SCOPE_RISK_READY", "info", "identity_warn",
                       "Scope risk was analyzed."),
    IdentityReasonCode("IDENTITY_TEMPORAL_VALIDITY_READY", "info", "identity_warn",
                       "Temporal validity was checked."),
    IdentityReasonCode("IDENTITY_AUTH_EXPIRED", "high", "identity_block",
                       "The authorization has expired."),
    IdentityReasonCode("IDENTITY_AGENT_STALE", "medium", "identity_requires_approval",
                       "The agent identity is stale."),
    IdentityReasonCode("IDENTITY_AGENT_ORPHANED", "high", "identity_block",
                       "The agent is orphaned (no valid delegator)."),
    IdentityReasonCode("IDENTITY_CREDENTIAL_OVERBROAD", "high", "identity_requires_approval",
                       "The credential scope is overbroad."),
    IdentityReasonCode("IDENTITY_DELEGATION_OVERBROAD", "high", "identity_requires_approval",
                       "The delegation scope is overbroad."),
    IdentityReasonCode("IDENTITY_RECURSIVE_DELEGATION_RISK", "high", "identity_requires_approval",
                       "Recursive delegation risk detected."),
    IdentityReasonCode("IDENTITY_ACCESS_REVIEW_READY", "info", "identity_warn",
                       "An access review was generated."),
    IdentityReasonCode("IDENTITY_REVOCATION_PLAN_READY", "info", "identity_warn",
                       "A revocation plan was generated."),
    IdentityReasonCode("IDENTITY_POLICY_TRUSTED", "info", "identity_trusted",
                       "The agent authorization is trusted."),
    IdentityReasonCode("IDENTITY_POLICY_WARN", "medium", "identity_warn",
                       "The agent authorization warrants attention."),
    IdentityReasonCode("IDENTITY_POLICY_APPROVAL_REQUIRED", "medium", "identity_requires_approval",
                       "The agent authorization requires human approval."),
    IdentityReasonCode("IDENTITY_POLICY_BLOCKED", "high", "identity_block",
                       "The agent authorization is blocked."),
    IdentityReasonCode("IDENTITY_POLICY_INSUFFICIENT_EVIDENCE", "medium",
                       "identity_insufficient_evidence", "Not enough evidence to decide."),
    IdentityReasonCode("IDENTITY_EVIDENCE_BUNDLE_READY", "info", "identity_warn",
                       "The identity evidence bundle is ready."),
    IdentityReasonCode("IDENTITY_PROOF_VALID", "info", "identity_proof_valid",
                       "The identity authorization proof verified successfully."),
    IdentityReasonCode("IDENTITY_PROOF_INVALID", "critical", "identity_proof_invalid",
                       "The identity authorization proof failed verification."),
    IdentityReasonCode("IDENTITY_REPORT_READY", "info", "identity_warn",
                       "A public-safe identity report was generated."),
    IdentityReasonCode("IDENTITY_FEED_READY", "info", "identity_warn",
                       "A downstream identity feed was generated."),
    IdentityReasonCode("IDENTITY_PRIVACY_VIOLATION", "critical", "identity_invalid",
                       "An identity artifact contained forbidden private content."),
    IdentityReasonCode("IDENTITY_FAKE_CLAIM_REJECTED", "critical", "identity_invalid",
                       "An identity artifact made a forbidden fake claim."),
)

_BY_CODE = {r.code: r for r in IDENTITY_REASON_CODES}


def reason(code: str) -> IdentityReasonCode | None:
    return _BY_CODE.get(code)


def is_reason(code: str) -> bool:
    return code in _BY_CODE


def decision_for_reason(code: str) -> str:
    entry = _BY_CODE.get(code)
    return entry.default_decision if entry else "identity_insufficient_evidence"


_RISK_RANK: dict[str, int] = {"unknown": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


def risk_rank(bucket: str) -> int:
    return _RISK_RANK.get(bucket, 0)


def worst_risk_bucket(buckets: tuple[str, ...], *, default: str = "unknown") -> str:
    """Return the highest (worst) risk bucket across the inputs."""
    known = [b for b in buckets if b in _RISK_RANK and b != "unknown"]
    if not known:
        return default
    return max(known, key=lambda b: _RISK_RANK[b])
