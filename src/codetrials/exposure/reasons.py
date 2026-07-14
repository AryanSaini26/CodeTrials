"""Agentic Exposure decision states and canonical vocabularies (v3.7).

Reuses every other area's evidence and adds the exposure decision states, blast-radius and path
buckets, node/edge/choke-point/remediation categories, feed targets, and the ``EXPOSURE_*`` reason
codes. Public-safe: codes, categories, and buckets only.
"""

from __future__ import annotations

from dataclasses import dataclass

# Exposure decision states.
EXPOSURE_STATES: tuple[str, ...] = (
    "exposure_low",
    "exposure_medium",
    "exposure_high",
    "exposure_critical",
    "exposure_unknown",
    "exposure_blocked_by_control",
    "exposure_requires_remediation",
    "exposure_insufficient_evidence",
    "exposure_proof_valid",
    "exposure_proof_invalid",
)

# Buckets.
BLAST_RADIUS_BUCKETS: tuple[str, ...] = ("none", "low", "medium", "high", "critical", "unknown")
PATH_STATUS_BUCKETS: tuple[str, ...] = (
    "blocked", "gated", "review_required", "unblocked", "unknown")
RISK_BUCKETS: tuple[str, ...] = ("low", "medium", "high", "critical", "unknown")
COUNT_BUCKETS: tuple[str, ...] = ("none", "few", "several", "many", "unknown")
COVERAGE_BUCKETS: tuple[str, ...] = ("none", "partial", "broad", "full", "unknown")
FRESHNESS_BUCKETS: tuple[str, ...] = ("fresh", "current", "stale", "expired", "missing", "unknown")
DEPTH_BUCKETS: tuple[str, ...] = ("shallow", "medium", "deep", "unknown")
PROOF_STATUS_BUCKETS: tuple[str, ...] = ("valid", "invalid", "missing", "unknown")

# Graph node categories.
NODE_CATEGORIES: tuple[str, ...] = (
    "agent_identity",
    "delegation",
    "authorization_envelope",
    "credential_scope",
    "mcp_server",
    "mcp_tool",
    "github_scope",
    "ci_scope",
    "agentic_change",
    "gateway_decision",
    "adr_incident",
    "trust_gap",
    "proof",
    "policy",
)

# Graph edge categories.
EDGE_CATEGORIES: tuple[str, ...] = (
    "delegated_to",
    "authorized_for",
    "can_use_tool",
    "can_access_mcp",
    "can_write_github",
    "can_trigger_ci",
    "can_create_change",
    "evaluated_by_gateway",
    "detected_by_adr",
    "has_trust_gap",
    "covered_by_proof",
    "blocked_by_policy",
    "requires_approval",
)

# Blast-radius scenarios.
BLAST_RADIUS_SCENARIOS: tuple[str, ...] = (
    "compromised-agent",
    "stale-authorization",
    "poisoned-mcp-tool",
    "overbroad-credential",
    "github-write-abuse",
    "ci-write-abuse",
    "missing-proof-before-merge",
    "gateway-policy-gap",
    "trust-evidence-stale",
    "adr-detection-missing",
)

# Control choke-point categories.
CHOKEPOINT_CATEGORIES: tuple[str, ...] = (
    "require_human_approval",
    "reduce_github_scope",
    "reduce_ci_scope",
    "block_mcp_tool",
    "require_mcp_auth",
    "expire_authorization",
    "rotate_credential",
    "enforce_gateway_policy",
    "require_scanner_evidence",
    "require_proof_before_merge",
    "refresh_trust_evidence",
    "enable_adr_detection",
)

# Remediation categories.
REMEDIATION_CATEGORIES: tuple[str, ...] = (
    "reduce_agent_scope",
    "reduce_tool_scope",
    "require_mcp_auth",
    "remove_untrusted_tool",
    "expire_stale_authorization",
    "rotate_credential",
    "require_human_approval",
    "tighten_gateway_policy",
    "require_scanner_evidence",
    "require_proof_gate",
    "refresh_trust_evidence",
    "enable_adr_rule",
    "add_live_pr_check",
)

# Counterfactual policy changes.
POLICY_CHANGES: tuple[str, ...] = (
    "require_approval_for_mcp_network_tools",
    "block_tools_without_auth",
    "require_valid_identity_envelope",
    "reduce_ci_write_scope",
    "require_proof_before_pr_success",
    "require_scanner_evidence",
    "expire_stale_authorizations",
    "rotate_overbroad_credentials",
)

# Scorecard dimensions.
SCORECARD_DIMENSIONS: tuple[str, ...] = (
    "agent_exposure",
    "identity_exposure",
    "delegation_exposure",
    "mcp_tool_exposure",
    "github_ci_exposure",
    "change_exposure",
    "gateway_control_coverage",
    "adr_detection_coverage",
    "trust_evidence_coverage",
    "proof_coverage",
    "policy_coverage",
)

# Graph source adapters (existing systems reused, never rebuilt).
GRAPH_SOURCES: tuple[str, ...] = (
    "identity",
    "mcp_trust",
    "change",
    "live",
    "gateway",
    "enterprise_gateway",
    "agentops",
    "workgraph",
    "skillchain",
    "sensor",
    "adr",
    "trust",
    "redteam",
)

# Feed targets (downstream systems the exposure decision projects into).
FEED_TARGETS: tuple[str, ...] = (
    "gateway", "mcp-trust", "identity", "change", "live", "trust", "adr", "agentops", "workgraph",
)


@dataclass(frozen=True, slots=True)
class ExposureReasonCode:
    code: str
    severity: str
    default_state: str
    description: str

    def to_dict(self) -> dict[str, object]:
        return {
            "code": self.code,
            "severity": self.severity,
            "default_state": self.default_state,
            "description": self.description,
        }


EXPOSURE_REASON_CODES: tuple[ExposureReasonCode, ...] = (
    ExposureReasonCode("EXPOSURE_INIT_READY", "info", "exposure_low",
                       "The exposure workspace was initialized."),
    ExposureReasonCode("EXPOSURE_GRAPH_READY", "info", "exposure_low",
                       "The source-free exposure graph was built."),
    ExposureReasonCode("EXPOSURE_GRAPH_INVALID", "high", "exposure_unknown",
                       "The exposure graph failed validation."),
    ExposureReasonCode("EXPOSURE_GRAPH_SOURCE_MISSING", "medium", "exposure_insufficient_evidence",
                       "No source-free source artifacts were available to build the graph."),
    ExposureReasonCode("EXPOSURE_PATHS_READY", "info", "exposure_low",
                       "Exposure paths were enumerated."),
    ExposureReasonCode("EXPOSURE_PATHS_INSUFFICIENT_EVIDENCE", "medium",
                       "exposure_insufficient_evidence",
                       "Not enough graph evidence to enumerate exposure paths."),
    ExposureReasonCode("EXPOSURE_BLAST_RADIUS_READY", "info", "exposure_medium",
                       "A blast-radius simulation completed."),
    ExposureReasonCode("EXPOSURE_BLAST_RADIUS_CRITICAL", "critical", "exposure_critical",
                       "A blast-radius simulation reached a critical radius."),
    ExposureReasonCode("EXPOSURE_CHOKEPOINTS_READY", "info", "exposure_medium",
                       "Control choke points were identified."),
    ExposureReasonCode("EXPOSURE_POLICY_SIMULATION_READY", "info", "exposure_medium",
                       "A counterfactual policy simulation completed."),
    ExposureReasonCode("EXPOSURE_POLICY_SIMULATION_INVALID", "high", "exposure_unknown",
                       "The policy simulation input failed validation."),
    ExposureReasonCode("EXPOSURE_SCORECARD_READY", "info", "exposure_medium",
                       "The exposure scorecard was built."),
    ExposureReasonCode("EXPOSURE_REMEDIATION_PLAN_READY", "info", "exposure_requires_remediation",
                       "A dry-run remediation plan was generated."),
    ExposureReasonCode("EXPOSURE_EVIDENCE_BUNDLE_READY", "info", "exposure_medium",
                       "The exposure evidence bundle is ready."),
    ExposureReasonCode("EXPOSURE_PROOF_VALID", "info", "exposure_proof_valid",
                       "The agentic exposure proof verified successfully."),
    ExposureReasonCode("EXPOSURE_PROOF_INVALID", "critical", "exposure_proof_invalid",
                       "The agentic exposure proof failed verification."),
    ExposureReasonCode("EXPOSURE_REPORT_READY", "info", "exposure_low",
                       "A public-safe exposure report was generated."),
    ExposureReasonCode("EXPOSURE_FEED_READY", "info", "exposure_low",
                       "A downstream exposure feed was generated."),
    ExposureReasonCode("EXPOSURE_PRIVACY_VIOLATION", "critical", "exposure_unknown",
                       "An exposure artifact contained forbidden private content."),
    ExposureReasonCode("EXPOSURE_FAKE_CLAIM_REJECTED", "critical", "exposure_unknown",
                       "An exposure artifact made a forbidden fake claim."),
)

_BY_CODE = {r.code: r for r in EXPOSURE_REASON_CODES}


def reason(code: str) -> ExposureReasonCode | None:
    return _BY_CODE.get(code)


def is_reason(code: str) -> bool:
    return code in _BY_CODE


def state_for_reason(code: str) -> str:
    entry = _BY_CODE.get(code)
    return entry.default_state if entry else "exposure_insufficient_evidence"


_RISK_RANK: dict[str, int] = {
    "none": 0, "unknown": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


def risk_rank(bucket: str) -> int:
    return _RISK_RANK.get(bucket, 0)


def worst_bucket(buckets: tuple[str, ...], *, default: str = "unknown") -> str:
    """Return the highest (worst) risk/blast-radius bucket across the inputs."""
    known = [b for b in buckets if b in _RISK_RANK and b not in ("unknown", "none")]
    if not known:
        return default
    return max(known, key=lambda b: _RISK_RANK[b])


def state_for_blast_radius(bucket: str) -> str:
    """Map a blast-radius bucket to an exposure decision state."""
    return {
        "none": "exposure_low",
        "low": "exposure_low",
        "medium": "exposure_medium",
        "high": "exposure_high",
        "critical": "exposure_critical",
    }.get(bucket, "exposure_unknown")
