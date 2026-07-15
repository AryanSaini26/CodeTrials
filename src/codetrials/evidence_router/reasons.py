"""Evidence Router decision states and canonical vocabularies (v3.9).

Reuses every other area's evidence and adds the router decision states, destination categories,
destination profiles, source-system/finding categories, event-schema categories, and the
``ROUTER_*`` reason codes. Public-safe: codes, categories, and buckets only.
"""

from __future__ import annotations

from dataclasses import dataclass

# Router decision states.
ROUTER_STATES: tuple[str, ...] = (
    "route_ready",
    "route_suppressed",
    "route_requires_review",
    "route_blocked_by_privacy",
    "route_insufficient_evidence",
    "route_export_preview_ready",
    "route_export_dry_run_ready",
    "route_export_confirm_required",
    "route_exported",
    "route_export_failed",
    "route_proof_valid",
    "route_proof_invalid",
)

# Destination categories.
DESTINATION_CATEGORIES: tuple[str, ...] = (
    "siem",
    "ticketing",
    "chatops",
    "incident_response",
    "github",
    "generic_webhook",
    "security_review",
    "audit_package",
)

# Supported destination profiles (audience/tool profiles, never real destinations).
DESTINATION_PROFILES: tuple[str, ...] = (
    "slack-security",
    "slack-platform",
    "jira-security",
    "jira-engineering",
    "linear-engineering",
    "github-issue",
    "github-pr-comment",
    "github-check",
    "pagerduty-security",
    "splunk-hec",
    "elastic-ecs",
    "datadog-event",
    "generic-webhook",
    "security-review-package",
)

# Source systems a finding may originate from (existing systems, reused not rebuilt).
SOURCE_SYSTEM_CATEGORIES: tuple[str, ...] = (
    "control_tower",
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
    "unknown",
)

# Finding categories the router can normalize.
FINDING_CATEGORIES: tuple[str, ...] = (
    "risk_drift",
    "control_failure",
    "slo_breach",
    "critical_exposure_path",
    "blast_radius_increase",
    "stale_authorization",
    "orphaned_agent",
    "overbroad_credential",
    "untrusted_mcp_tool",
    "mcp_auth_regression",
    "agentic_change_without_proof",
    "github_ci_scope_expansion",
    "scanner_evidence_missing",
    "adr_incident",
    "trust_gap",
    "proof_failure",
    "unknown_finding",
)

# Event schema categories (OCSF/ECS-style, source-free).
EVENT_SCHEMA_CATEGORIES: tuple[str, ...] = (
    "ocsf_detection_finding",
    "ocsf_security_finding",
    "ocsf_iam_analysis_finding",
    "ocsf_incident_finding",
    "ocsf_application_security_posture",
    "ecs_event",
    "unknown_event",
)

# Alert / ticket categories.
ALERT_CATEGORIES: tuple[str, ...] = (
    "agentic_risk_alert",
    "agentic_incident_alert",
    "agentic_exposure_alert",
    "agentic_proof_failure_alert",
    "unknown_alert",
)
TICKET_CATEGORIES: tuple[str, ...] = (
    "agentic_risk_remediation",
    "agentic_exposure_remediation",
    "agentic_authorization_remediation",
    "agentic_mcp_remediation",
    "agentic_proof_remediation",
    "unknown_ticket",
)

# Buckets.
SEVERITY_BUCKETS: tuple[str, ...] = ("none", "low", "medium", "high", "critical", "unknown")
PRIORITY_BUCKETS: tuple[str, ...] = ("low", "medium", "high", "critical", "unknown")
RISK_BUCKETS: tuple[str, ...] = ("low", "medium", "high", "critical", "unknown")
FRESHNESS_BUCKETS: tuple[str, ...] = ("fresh", "current", "stale", "expired", "missing", "unknown")
PROOF_STATUS_BUCKETS: tuple[str, ...] = ("valid", "invalid", "missing", "unknown")
PRIVACY_STATUS_BUCKETS: tuple[str, ...] = ("passed", "failed", "unknown")
EXPORT_MODE_BUCKETS: tuple[str, ...] = ("preview", "dry_run", "confirm", "unknown")
EXPORT_STATUS_BUCKETS: tuple[str, ...] = (
    "preview_ready", "dry_run_ready", "confirm_required", "recorded_intent", "failed", "unknown")
OWNER_CATEGORIES: tuple[str, ...] = (
    "platform_team", "security_team", "appsec_team", "individual_engineer", "shared_service",
    "unknown")
REMEDIATION_CATEGORIES: tuple[str, ...] = (
    "reduce_agent_scope", "expire_authorization", "rotate_credential", "require_mcp_auth",
    "block_untrusted_tool", "tighten_gateway_policy", "require_github_check",
    "require_proof_before_merge", "refresh_trust_evidence", "enable_adr_rule",
    "open_security_review", "unknown")

# Evidence sources the linker looks for (proof-backed, source-free).
EVIDENCE_SOURCES: tuple[str, ...] = (
    "control_tower",
    "exposure",
    "identity",
    "mcp_trust",
    "change",
    "live",
    "adr",
    "trust",
    "gateway",
    "sensor",
    "redteam",
)

# Feed targets.
FEED_TARGETS: tuple[str, ...] = ("trust", "control-tower", "launch", "adr")

# Preview audience profiles.
ALERT_AUDIENCE_PROFILES: tuple[str, ...] = (
    "security-team", "platform-team", "appsec-team", "leadership", "siem", "observability")
TICKET_AUDIENCE_PROFILES: tuple[str, ...] = ("engineering", "security", "appsec")


@dataclass(frozen=True, slots=True)
class RouterReasonCode:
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


ROUTER_REASON_CODES: tuple[RouterReasonCode, ...] = (
    RouterReasonCode("ROUTER_INIT_READY", "info", "route_ready",
                     "The Evidence Router workspace was initialized."),
    RouterReasonCode("ROUTER_CONFIG_VALID", "info", "route_ready",
                     "The Evidence Router config validated (source-free, preview-first)."),
    RouterReasonCode("ROUTER_CONFIG_INVALID", "high", "route_insufficient_evidence",
                     "The Evidence Router config failed validation."),
    RouterReasonCode("ROUTER_FINDING_INGESTED", "info", "route_ready",
                     "A source-free finding was ingested from a fixture."),
    RouterReasonCode("ROUTER_FINDING_INVALID", "high", "route_insufficient_evidence",
                     "A finding failed source-free validation."),
    RouterReasonCode("ROUTER_EVIDENCE_LINKED", "info", "route_ready",
                     "Source-free evidence and proofs were linked to the finding."),
    RouterReasonCode("ROUTER_EVIDENCE_MISSING", "medium", "route_requires_review",
                     "Optional routing evidence was missing."),
    RouterReasonCode("ROUTER_PROFILE_VALID", "info", "route_ready",
                     "A destination profile validated."),
    RouterReasonCode("ROUTER_PROFILE_INVALID", "high", "route_insufficient_evidence",
                     "A destination profile failed validation."),
    RouterReasonCode("ROUTER_DECISION_READY", "info", "route_ready",
                     "A source-free routing decision was generated."),
    RouterReasonCode("ROUTER_DECISION_SUPPRESSED", "info", "route_suppressed",
                     "The routing decision suppressed delivery for this finding."),
    RouterReasonCode("ROUTER_OCSF_EVENT_READY", "info", "route_export_preview_ready",
                     "A source-free OCSF-style event was generated."),
    RouterReasonCode("ROUTER_ECS_EVENT_READY", "info", "route_export_preview_ready",
                     "A source-free ECS-style event was generated."),
    RouterReasonCode("ROUTER_SLACK_PREVIEW_READY", "info", "route_export_preview_ready",
                     "A source-free Slack alert preview was generated."),
    RouterReasonCode("ROUTER_JIRA_PREVIEW_READY", "info", "route_export_preview_ready",
                     "A source-free Jira ticket preview was generated."),
    RouterReasonCode("ROUTER_LINEAR_PREVIEW_READY", "info", "route_export_preview_ready",
                     "A source-free Linear ticket preview was generated."),
    RouterReasonCode("ROUTER_GITHUB_PREVIEW_READY", "info", "route_export_preview_ready",
                     "A source-free GitHub issue/check/comment preview was generated."),
    RouterReasonCode("ROUTER_PAGERDUTY_PREVIEW_READY", "info", "route_export_preview_ready",
                     "A source-free PagerDuty event preview was generated."),
    RouterReasonCode("ROUTER_SPLUNK_PREVIEW_READY", "info", "route_export_preview_ready",
                     "A source-free Splunk HEC preview was generated."),
    RouterReasonCode("ROUTER_ELASTIC_PREVIEW_READY", "info", "route_export_preview_ready",
                     "A source-free Elastic event preview was generated."),
    RouterReasonCode("ROUTER_DATADOG_PREVIEW_READY", "info", "route_export_preview_ready",
                     "A source-free Datadog event preview was generated."),
    RouterReasonCode("ROUTER_WEBHOOK_PREVIEW_READY", "info", "route_export_preview_ready",
                     "A source-free generic webhook preview was generated."),
    RouterReasonCode("ROUTER_EXPORT_DRY_RUN_READY", "info", "route_export_dry_run_ready",
                     "A dry-run export was prepared; no live call was made."),
    RouterReasonCode("ROUTER_EXPORT_CONFIRM_REQUIRED", "medium", "route_export_confirm_required",
                     "A live export requires confirmation and is disabled by default."),
    RouterReasonCode("ROUTER_EXPORT_PROOF_VALID", "info", "route_proof_valid",
                     "The export proof verified successfully."),
    RouterReasonCode("ROUTER_EXPORT_PROOF_INVALID", "critical", "route_proof_invalid",
                     "The export proof failed verification."),
    RouterReasonCode("ROUTER_REPORT_READY", "info", "route_ready",
                     "A public-safe Evidence Router report was generated."),
    RouterReasonCode("ROUTER_PRIVACY_VIOLATION", "critical", "route_blocked_by_privacy",
                     "An Evidence Router artifact contained forbidden private content."),
    RouterReasonCode("ROUTER_FAKE_CLAIM_REJECTED", "critical", "route_blocked_by_privacy",
                     "An Evidence Router artifact made a forbidden fake claim."),
)

_BY_CODE = {r.code: r for r in ROUTER_REASON_CODES}


def reason(code: str) -> RouterReasonCode | None:
    return _BY_CODE.get(code)


def is_reason(code: str) -> bool:
    return code in _BY_CODE


def state_for_reason(code: str) -> str:
    entry = _BY_CODE.get(code)
    return entry.default_state if entry else "route_insufficient_evidence"


_RISK_RANK: dict[str, int] = {
    "none": 0, "unknown": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


def risk_rank(bucket: str) -> int:
    return _RISK_RANK.get(bucket, 0)


def worst_bucket(buckets: tuple[str, ...], *, default: str = "unknown") -> str:
    """Return the highest (worst) severity/risk bucket across the inputs."""
    known = [b for b in buckets if b in _RISK_RANK and b not in ("unknown", "none")]
    if not known:
        return default
    return max(known, key=lambda b: _RISK_RANK[b])


def category_for_destination(profile: str) -> str:
    """Map a destination profile to its destination category."""
    if profile.startswith("slack"):
        return "chatops"
    if profile.startswith("jira") or profile.startswith("linear"):
        return "ticketing"
    if profile.startswith("github"):
        return "github"
    if profile.startswith("pagerduty"):
        return "incident_response"
    if profile in ("splunk-hec", "elastic-ecs", "datadog-event"):
        return "siem"
    if profile == "generic-webhook":
        return "generic_webhook"
    if profile == "security-review-package":
        return "security_review"
    return "generic_webhook"
