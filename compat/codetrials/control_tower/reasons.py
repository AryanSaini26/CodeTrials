"""Control Tower decision states and canonical vocabularies (v3.8).

Reuses every other area's evidence and adds the Control Tower decision states, drift/control/SLO/
trend buckets, snapshot-source, drift, control, SLO, mobilization, export-profile, and feed
vocabularies, and the ``CONTROL_TOWER_*`` reason codes. Public-safe: codes, categories, and buckets
only.
"""

from __future__ import annotations

from dataclasses import dataclass

# Control Tower decision states.
CONTROL_TOWER_STATES: tuple[str, ...] = (
    "control_tower_healthy",
    "control_tower_warn",
    "control_tower_action_required",
    "control_tower_critical",
    "control_tower_insufficient_evidence",
    "control_tower_proof_valid",
    "control_tower_proof_invalid",
)

# Buckets.
DRIFT_SEVERITY_BUCKETS: tuple[str, ...] = ("none", "low", "medium", "high", "critical", "unknown")
CONTROL_STATUS_BUCKETS: tuple[str, ...] = (
    "passing", "warning", "failing", "missing_evidence", "not_applicable", "unknown")
SLO_STATUS_BUCKETS: tuple[str, ...] = ("met", "at_risk", "breached", "missing_evidence", "unknown")
RISK_BUCKETS: tuple[str, ...] = ("low", "medium", "high", "critical", "unknown")
PRIORITY_BUCKETS: tuple[str, ...] = ("low", "medium", "high", "critical", "unknown")
CONFIDENCE_BUCKETS: tuple[str, ...] = ("low", "medium", "high", "unknown")
FRESHNESS_BUCKETS: tuple[str, ...] = ("fresh", "current", "stale", "expired", "missing", "unknown")
PROOF_STATUS_BUCKETS: tuple[str, ...] = ("valid", "invalid", "missing", "unknown")
PERIOD_BUCKETS: tuple[str, ...] = ("daily", "weekly", "monthly", "adhoc", "unknown")
COUNT_BUCKETS: tuple[str, ...] = ("none", "few", "several", "many", "unknown")

# Snapshot sources (existing systems reused, never rebuilt).
SNAPSHOT_SOURCES: tuple[str, ...] = (
    "exposure",
    "identity",
    "mcp_trust",
    "change",
    "live",
    "gateway",
    "adr",
    "trust",
    "sensor",
    "redteam",
    "agentops",
    "workgraph",
    "skillchain",
)

# Risk drift categories.
DRIFT_CATEGORIES: tuple[str, ...] = (
    "new_high_risk_agent",
    "new_stale_authorization",
    "new_orphaned_agent",
    "new_overbroad_credential",
    "new_untrusted_mcp_tool",
    "new_mcp_auth_regression",
    "new_tool_drift_signal",
    "new_permission_expansion",
    "new_unblocked_exposure_path",
    "new_blast_radius_increase",
    "new_agentic_change_without_proof",
    "new_github_ci_scope_expansion",
    "new_scanner_evidence_missing",
    "new_trust_gap",
    "new_adr_incident_category",
    "new_proof_failure",
    "unknown_drift",
)

# Continuous control categories.
CONTROL_CATEGORIES: tuple[str, ...] = (
    "proof_before_merge",
    "github_check_required",
    "mcp_auth_required",
    "mcp_trusted_tools_only",
    "gateway_policy_enforced",
    "identity_envelope_fresh",
    "authorization_not_expired",
    "no_orphaned_agents",
    "adr_detection_enabled",
    "trust_evidence_fresh",
    "scanner_evidence_present",
    "live_bridge_config_valid",
    "privacy_guard_active",
    "fake_claim_guard_active",
    "proof_verification_passing",
)

# Default policy SLOs.
POLICY_SLOS: tuple[str, ...] = (
    "no_critical_unblocked_exposure_paths",
    "no_stale_high_risk_authorization",
    "no_untrusted_mcp_network_tool",
    "no_agentic_pr_without_proof",
    "no_failed_scanner_promoted_to_approve",
    "no_expired_authorization_with_write_access",
    "no_missing_gateway_policy_for_sensitive_tool",
    "no_proof_older_than_freshness_bucket",
    "no_critical_adr_without_response_plan",
    "all_public_artifacts_source_free",
)

# Trend categories.
TREND_CATEGORIES: tuple[str, ...] = (
    "risk_improved",
    "risk_unchanged",
    "risk_worsened",
    "evidence_fresh",
    "evidence_stale",
    "proof_fresh",
    "proof_stale",
    "control_stable",
    "control_degraded",
    "control_recovered",
)

# Remediation mobilization actions.
MOBILIZATION_ACTIONS: tuple[str, ...] = (
    "reduce_agent_scope",
    "expire_authorization",
    "rotate_credential",
    "require_mcp_auth",
    "block_untrusted_tool",
    "tighten_gateway_policy",
    "require_github_check",
    "require_proof_before_merge",
    "refresh_trust_evidence",
    "enable_adr_rule",
    "open_ticket_preview",
    "create_security_review_packet",
    "schedule_followup_snapshot",
)

# Owner categories for mobilization (no real names).
OWNER_CATEGORIES: tuple[str, ...] = (
    "platform_team", "security_team", "appsec_team", "individual_engineer", "shared_service",
    "unknown",
)

# Alert/ticket export profiles.
EXPORT_PROFILES: tuple[str, ...] = (
    "slack",
    "jira",
    "linear",
    "github_issues",
    "pagerduty",
    "splunk",
    "elastic",
    "datadog",
    "generic_webhook",
)

# Preview audience profiles.
ALERT_PROFILES: tuple[str, ...] = ("security-team", "platform-team", "appsec-team", "leadership")
TICKET_PROFILES: tuple[str, ...] = ("engineering", "security", "appsec")

# Feed targets.
FEED_TARGETS: tuple[str, ...] = ("trust", "exposure", "adr", "live", "launch")

# Schedule frequencies.
SCHEDULE_FREQUENCIES: tuple[str, ...] = ("daily", "weekly", "monthly")


@dataclass(frozen=True, slots=True)
class ControlTowerReasonCode:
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


CONTROL_TOWER_REASON_CODES: tuple[ControlTowerReasonCode, ...] = (
    ControlTowerReasonCode("CONTROL_TOWER_INIT_READY", "info", "control_tower_healthy",
                           "The Control Tower workspace was initialized."),
    ControlTowerReasonCode("CONTROL_TOWER_SNAPSHOT_READY", "info", "control_tower_healthy",
                           "A source-free posture snapshot was created."),
    ControlTowerReasonCode("CONTROL_TOWER_SNAPSHOT_INVALID", "high",
                           "control_tower_insufficient_evidence",
                           "The posture snapshot failed validation."),
    ControlTowerReasonCode("CONTROL_TOWER_DRIFT_READY", "info", "control_tower_warn",
                           "Risk drift was computed against the previous snapshot."),
    ControlTowerReasonCode("CONTROL_TOWER_DRIFT_CRITICAL", "critical", "control_tower_critical",
                           "Critical risk drift was detected."),
    ControlTowerReasonCode("CONTROL_TOWER_CONTROLS_READY", "info", "control_tower_healthy",
                           "Continuous control validation completed."),
    ControlTowerReasonCode("CONTROL_TOWER_CONTROL_FAILING", "high",
                           "control_tower_action_required", "A continuous control is failing."),
    ControlTowerReasonCode("CONTROL_TOWER_SLO_READY", "info", "control_tower_healthy",
                           "Policy SLOs were evaluated."),
    ControlTowerReasonCode("CONTROL_TOWER_SLO_BREACHED", "high", "control_tower_action_required",
                           "A policy SLO was breached."),
    ControlTowerReasonCode("CONTROL_TOWER_TRIAGE_READY", "info", "control_tower_warn",
                           "A triage prioritization plan was generated."),
    ControlTowerReasonCode("CONTROL_TOWER_MOBILIZATION_READY", "info",
                           "control_tower_action_required",
                           "A dry-run remediation mobilization plan was generated."),
    ControlTowerReasonCode("CONTROL_TOWER_DIGEST_READY", "info", "control_tower_healthy",
                           "A weekly/monthly digest was generated."),
    ControlTowerReasonCode("CONTROL_TOWER_ALERT_PREVIEW_READY", "info", "control_tower_warn",
                           "A source-free alert preview was generated."),
    ControlTowerReasonCode("CONTROL_TOWER_TICKET_PREVIEW_READY", "info", "control_tower_warn",
                           "A source-free ticket preview was generated."),
    ControlTowerReasonCode("CONTROL_TOWER_EXPORT_DRY_RUN_READY", "info", "control_tower_warn",
                           "A dry-run export was prepared; no live call was made."),
    ControlTowerReasonCode("CONTROL_TOWER_EXPORT_CONFIRM_REQUIRED", "medium",
                           "control_tower_warn",
                           "A live export requires confirmation and is disabled by default."),
    ControlTowerReasonCode("CONTROL_TOWER_EVIDENCE_BUNDLE_READY", "info", "control_tower_healthy",
                           "The Control Tower evidence bundle is ready."),
    ControlTowerReasonCode("CONTROL_TOWER_PROOF_VALID", "info", "control_tower_proof_valid",
                           "The continuous-monitoring proof verified successfully."),
    ControlTowerReasonCode("CONTROL_TOWER_PROOF_INVALID", "critical",
                           "control_tower_proof_invalid",
                           "The continuous-monitoring proof failed verification."),
    ControlTowerReasonCode("CONTROL_TOWER_REPORT_READY", "info", "control_tower_healthy",
                           "A public-safe Control Tower report was generated."),
    ControlTowerReasonCode("CONTROL_TOWER_FEED_READY", "info", "control_tower_healthy",
                           "A downstream Control Tower feed was generated."),
    ControlTowerReasonCode("CONTROL_TOWER_PRIVACY_VIOLATION", "critical",
                           "control_tower_insufficient_evidence",
                           "A Control Tower artifact contained forbidden private content."),
    ControlTowerReasonCode("CONTROL_TOWER_FAKE_CLAIM_REJECTED", "critical",
                           "control_tower_insufficient_evidence",
                           "A Control Tower artifact made a forbidden fake claim."),
)

_BY_CODE = {r.code: r for r in CONTROL_TOWER_REASON_CODES}


def reason(code: str) -> ControlTowerReasonCode | None:
    return _BY_CODE.get(code)


def is_reason(code: str) -> bool:
    return code in _BY_CODE


def state_for_reason(code: str) -> str:
    entry = _BY_CODE.get(code)
    return entry.default_state if entry else "control_tower_insufficient_evidence"


_RISK_RANK: dict[str, int] = {
    "none": 0, "unknown": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


def risk_rank(bucket: str) -> int:
    return _RISK_RANK.get(bucket, 0)


def worst_bucket(buckets: tuple[str, ...], *, default: str = "unknown") -> str:
    """Return the highest (worst) risk/drift bucket across the inputs."""
    known = [b for b in buckets if b in _RISK_RANK and b not in ("unknown", "none")]
    if not known:
        return default
    return max(known, key=lambda b: _RISK_RANK[b])


def state_for_severity(bucket: str) -> str:
    """Map a drift/risk severity bucket to a Control Tower decision state."""
    return {
        "none": "control_tower_healthy",
        "low": "control_tower_healthy",
        "medium": "control_tower_warn",
        "high": "control_tower_action_required",
        "critical": "control_tower_critical",
    }.get(bucket, "control_tower_insufficient_evidence")
