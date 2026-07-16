"""Agent Trust Exchange decision states, vocabularies, and reason codes (v4.2).

Public-safe: codes, categories, and buckets only. The exchange verifies existing identity/authority
and composes existing CodeTrials assurance evidence — these vocabularies describe admission
outcomes, never re-implement identity, authorization, or detection.
"""

from __future__ import annotations

from dataclasses import dataclass

# Admission decision outcomes.
ADMISSION_DECISIONS: tuple[str, ...] = (
    "allow", "require_approval", "deny", "insufficient_evidence")

# Passport posture (compiled from evidence).
POSTURE_STATES: tuple[str, ...] = (
    "healthy", "restricted", "approval_required", "blocked", "insufficient_evidence")

# Identity / authority / passport statuses.
IDENTITY_STATUSES: tuple[str, ...] = ("verified", "invalid", "unsupported", "unknown")
AUTHORITY_STATUSES: tuple[str, ...] = ("valid", "insufficient", "expired", "revoked", "unknown")
PASSPORT_STATUSES: tuple[str, ...] = (
    "valid", "expired", "revoked", "tampered", "insufficient_evidence", "unknown")

# Buckets.
CONFIDENCE_BUCKETS: tuple[str, ...] = ("low", "medium", "high", "unknown")
FRESHNESS_BUCKETS: tuple[str, ...] = ("fresh", "current", "stale", "expired", "missing", "unknown")
DELEGATION_DEPTH_BUCKETS: tuple[str, ...] = ("direct", "one_hop", "multi_hop", "excessive",
                                             "unknown")
RESOURCE_SCOPE_BUCKETS: tuple[str, ...] = (
    "single_repository", "team", "organization", "multi_org", "unknown")
TRUST_TIER_CATEGORIES: tuple[str, ...] = ("self", "partner", "external", "unknown")

# Credential and authority formats CodeTrials verifies (never issues).
CREDENTIAL_TYPES: tuple[str, ...] = (
    "codetrials_identity", "oidc", "jwt", "spiffe_jwt", "spiffe_x509", "did_web", "fixture")
AUTHORITY_FORMATS: tuple[str, ...] = (
    "codetrials_identity", "oauth_scope", "external_grant", "capability_token", "mcp_auth",
    "fixture")

# Agent and runtime categories.
AGENT_CATEGORIES: tuple[str, ...] = (
    "coding_agent", "review_agent", "qa_agent", "deploy_agent", "unknown")
RUNTIME_CATEGORIES: tuple[str, ...] = (
    "internal_managed", "external_managed", "self_hosted", "unknown")

# Protected surfaces (initial wedge: developer infrastructure).
PROTECTED_SURFACES: tuple[str, ...] = (
    "github", "github_pr", "ci", "mcp", "internal_api", "artifact_registry", "deploy_api",
    "security_api")

# Capability categories.
CAPABILITY_CATEGORIES: tuple[str, ...] = (
    "repository_read",
    "pull_request_review",
    "repository_write",
    "pr_comment_write",
    "check_create",
    "workflow_modify",
    "branch_create",
    "merge_request",
    "secret_access",
    "deploy_trigger",
    "release_approval",
    "artifact_publish",
    "mcp_tool_call",
    "unknown",
)

# Deployment/gateway modes.
GATEWAY_MODES: tuple[str, ...] = (
    "sdk", "sidecar", "reverse_proxy", "mcp_proxy", "github_app", "ci_admission")

# Evidence adapters (existing CodeTrials systems, never rebuilt).
ASSURANCE_SOURCES: tuple[str, ...] = (
    "contract", "identity", "mcp_trust", "exposure", "change", "live", "gateway", "control_tower",
    "trust")


@dataclass(frozen=True, slots=True)
class ExchangeReasonCode:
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


EXCHANGE_REASON_CODES: tuple[ExchangeReasonCode, ...] = (
    ExchangeReasonCode("EXCHANGE_IDENTITY_VALID", "info", "allow",
                       "The agent's identity credential verified."),
    ExchangeReasonCode("EXCHANGE_IDENTITY_INVALID", "high", "deny",
                       "The agent's identity credential failed verification."),
    ExchangeReasonCode("EXCHANGE_ISSUER_UNTRUSTED", "high", "deny",
                       "The passport issuer is not trusted."),
    ExchangeReasonCode("EXCHANGE_AUTHORITY_VALID", "info", "allow",
                       "The delegated authority verified."),
    ExchangeReasonCode("EXCHANGE_AUTHORITY_INSUFFICIENT", "high", "deny",
                       "The delegated authority does not cover the requested capability."),
    ExchangeReasonCode("EXCHANGE_PASSPORT_VALID", "info", "allow",
                       "The Assurance Passport verified."),
    ExchangeReasonCode("EXCHANGE_PASSPORT_EXPIRED", "medium", "insufficient_evidence",
                       "The Assurance Passport has expired."),
    ExchangeReasonCode("EXCHANGE_PASSPORT_REVOKED", "high", "deny",
                       "The Assurance Passport has been revoked."),
    ExchangeReasonCode("EXCHANGE_PASSPORT_TAMPERED", "critical", "deny",
                       "The Assurance Passport failed signature verification."),
    ExchangeReasonCode("EXCHANGE_ASSURANCE_BREACHED", "high", "deny",
                       "A passport-blocking assurance objective is breached."),
    ExchangeReasonCode("EXCHANGE_EVIDENCE_STALE", "medium", "insufficient_evidence",
                       "The passport's assurance evidence is stale."),
    ExchangeReasonCode("EXCHANGE_AUDIENCE_MISMATCH", "high", "deny",
                       "The passport audience does not match the relying party."),
    ExchangeReasonCode("EXCHANGE_CAPABILITY_NOT_ALLOWED", "high", "deny",
                       "The requested capability is blocked by posture or policy."),
    ExchangeReasonCode("EXCHANGE_APPROVAL_REQUIRED", "info", "require_approval",
                       "The requested capability requires human approval."),
    ExchangeReasonCode("EXCHANGE_POLICY_DENY", "high", "deny",
                       "A relying-party policy rule explicitly denies the action."),
    ExchangeReasonCode("EXCHANGE_INSUFFICIENT_EVIDENCE", "medium", "insufficient_evidence",
                       "There is insufficient evidence to admit the action."),
    ExchangeReasonCode("EXCHANGE_INIT_READY", "info", "allow",
                       "The exchange workspace was initialized."),
    ExchangeReasonCode("EXCHANGE_CONFIG_INVALID", "high", "deny",
                       "The exchange config failed validation."),
    ExchangeReasonCode("EXCHANGE_REPLAY_DETECTED", "high", "deny",
                       "A replayed admission request was detected."),
    ExchangeReasonCode("EXCHANGE_PERMIT_VALID", "info", "allow",
                       "The action permit verified and authorizes this action."),
    ExchangeReasonCode("EXCHANGE_PERMIT_INVALID", "high", "deny",
                       "The action permit failed verification."),
    ExchangeReasonCode("EXCHANGE_BYPASS_DETECTED", "critical", "deny",
                       "A gateway bypass was detected."),
    ExchangeReasonCode("EXCHANGE_PRIVACY_VIOLATION", "critical", "deny",
                       "An exchange artifact contained forbidden private content."),
    ExchangeReasonCode("EXCHANGE_FAKE_CLAIM_REJECTED", "critical", "deny",
                       "An exchange artifact made a forbidden fake claim."),
    # --- v4.3 External Agent Trust Pilot Runtime reason codes --------------------
    ExchangeReasonCode("EXCHANGE_SIGNATURE_INVALID", "critical", "deny",
                       "A public-key signature failed verification."),
    ExchangeReasonCode("EXCHANGE_ALGORITHM_UNSUPPORTED", "high", "deny",
                       "The signing algorithm is not on the allowlist."),
    ExchangeReasonCode("EXCHANGE_ISSUER_UNKNOWN", "high", "deny",
                       "The passport issuer is not in the trust bundle."),
    ExchangeReasonCode("EXCHANGE_ISSUER_REVOKED", "high", "deny",
                       "The passport issuer has been revoked."),
    ExchangeReasonCode("EXCHANGE_KEY_UNKNOWN", "high", "deny",
                       "The signing key id is not a trusted verification key."),
    ExchangeReasonCode("EXCHANGE_KEY_REVOKED", "high", "deny",
                       "The signing key has been revoked."),
    ExchangeReasonCode("EXCHANGE_PASSPORT_NOT_YET_VALID", "medium", "insufficient_evidence",
                       "The Assurance Passport is not yet valid (before not-before)."),
    ExchangeReasonCode("EXCHANGE_EVIDENCE_MISSING", "medium", "insufficient_evidence",
                       "Required assurance evidence is missing from the manifest."),
    ExchangeReasonCode("EXCHANGE_AUTHORITY_MISSING", "high", "deny",
                       "The delegated authority required for this action is missing."),
    ExchangeReasonCode("EXCHANGE_AUTHORITY_EXCEEDED", "high", "deny",
                       "The requested action exceeds the delegated authority."),
    ExchangeReasonCode("EXCHANGE_RESOURCE_MISMATCH", "high", "deny",
                       "The permit or passport does not bind to this resource."),
    ExchangeReasonCode("EXCHANGE_ACTION_PROFILE_MISMATCH", "high", "deny",
                       "The requested action profile is not covered by the passport."),
    ExchangeReasonCode("EXCHANGE_PERMIT_REPLAY", "high", "deny",
                       "The action permit was already consumed (replay)."),
    ExchangeReasonCode("EXCHANGE_PERMIT_EXPIRED", "high", "deny",
                       "The action permit has expired."),
    ExchangeReasonCode("EXCHANGE_POSTURE_DEGRADED", "high", "deny",
                       "A posture event degraded trust below the admission threshold."),
    ExchangeReasonCode("EXCHANGE_ARTIFACT_VERSION_UNSUPPORTED", "high", "deny",
                       "The artifact schema version is not supported."),
    ExchangeReasonCode("EXCHANGE_INTERNAL_ERROR", "critical", "deny",
                       "An unexpected internal error occurred; failing closed."),
)

_BY_CODE = {r.code: r for r in EXCHANGE_REASON_CODES}


def reason(code: str) -> ExchangeReasonCode | None:
    return _BY_CODE.get(code)


def is_reason(code: str) -> bool:
    return code in _BY_CODE


def decision_for_reason(code: str) -> str:
    entry = _BY_CODE.get(code)
    return entry.default_decision if entry else "insufficient_evidence"


# Decision precedence: explicit deny → invalid → insufficient → approval → allow.
_DECISION_RANK: dict[str, int] = {
    "deny": 3, "insufficient_evidence": 2, "require_approval": 1, "allow": 0}


def decision_rank(decision: str) -> int:
    return _DECISION_RANK.get(decision, 2)


def worst_decision(decisions: tuple[str, ...], *, default: str = "insufficient_evidence") -> str:
    """Return the most restrictive decision (explicit deny wins)."""
    if not decisions:
        return default
    return max(decisions, key=decision_rank)
