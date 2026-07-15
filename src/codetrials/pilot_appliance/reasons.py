"""Pilot Appliance + Assessment decision states and vocabularies (v4.0).

Adds the pilot/assessment decision states, finding review states, pilot success states, source and
finding categories, connection status buckets, remediation categories, and the ``PILOT_*`` /
``ASSESSMENT_*`` reason codes. Public-safe: codes, categories, and buckets only.
"""

from __future__ import annotations

from dataclasses import dataclass

# Pilot appliance + assessment decision states.
PILOT_STATES: tuple[str, ...] = (
    "pilot_ready",
    "pilot_warn",
    "pilot_blocked",
    "pilot_insufficient_evidence",
)

ASSESSMENT_STATES: tuple[str, ...] = (
    "assessment_ready",
    "assessment_running",
    "assessment_complete",
    "assessment_needs_review",
    "assessment_blocked",
    "assessment_proof_valid",
    "assessment_proof_invalid",
)

# Finding review states.
REVIEW_STATES: tuple[str, ...] = (
    "new",
    "triaged",
    "accepted_risk",
    "needs_fix",
    "false_positive",
    "fixed",
    "deferred",
    "insufficient_evidence",
)

# Pilot success states.
SUCCESS_STATES: tuple[str, ...] = (
    "not_started",
    "configured",
    "evidence_connected",
    "assessment_run",
    "findings_reviewed",
    "report_delivered",
    "renewal_candidate",
    "not_ready",
)

# Buckets.
RISK_BUCKETS: tuple[str, ...] = ("low", "medium", "high", "critical", "unknown")
SEVERITY_BUCKETS: tuple[str, ...] = ("none", "low", "medium", "high", "critical", "unknown")
PRIORITY_BUCKETS: tuple[str, ...] = ("low", "medium", "high", "critical", "unknown")
PROOF_STATUS_BUCKETS: tuple[str, ...] = ("valid", "invalid", "missing", "unknown")
INSTALL_MODE_BUCKETS: tuple[str, ...] = (
    "local_self_hosted", "docker_compose", "dev", "unknown")
DEPLOYMENT_PROFILES: tuple[str, ...] = ("docker_compose", "local_process", "unknown")
CONNECTION_STATUS_BUCKETS: tuple[str, ...] = (
    "not_configured", "configured", "validated", "warning", "blocked", "optional_missing",
    "unknown")
ASSESSMENT_PHASE_BUCKETS: tuple[str, ...] = (
    "scope", "connect", "run", "findings", "review", "remediation", "evidence", "report",
    "security_review", "success", "renewal", "unknown")
SUCCESS_METRIC_BUCKETS: tuple[str, ...] = ("none", "few", "several", "many", "unknown")
RENEWAL_SIGNAL_BUCKETS: tuple[str, ...] = ("strong", "moderate", "weak", "none", "unknown")
REPORT_STATUS_BUCKETS: tuple[str, ...] = ("ready", "partial", "missing", "unknown")
EXPORT_STATUS_BUCKETS: tuple[str, ...] = ("ready", "partial", "missing", "unknown")
REVIEW_CONFIDENCE_BUCKETS: tuple[str, ...] = ("low", "medium", "high", "unknown")

# Source systems a finding may originate from.
SOURCE_SYSTEM_CATEGORIES: tuple[str, ...] = (
    "control_tower", "exposure", "identity", "mcp_trust", "change", "live", "gateway", "adr",
    "trust", "evidence_router", "redteam", "unknown")

# Evidence source categories for connection planning.
EVIDENCE_SOURCE_CATEGORIES: tuple[str, ...] = (
    "github_app",
    "github_actions",
    "scanner_evidence",
    "mcp_inventory",
    "agent_identity",
    "control_tower",
    "exposure",
    "trust_center",
    "adr",
    "gateway",
    "evidence_router",
)

# Required vs optional connectors.
REQUIRED_CONNECTORS: tuple[str, ...] = ("github_app", "agent_identity", "control_tower")

# Finding categories the assessment can collect.
FINDING_CATEGORIES: tuple[str, ...] = (
    "risk_drift", "control_failure", "slo_breach", "critical_exposure_path",
    "blast_radius_increase", "stale_authorization", "orphaned_agent", "overbroad_credential",
    "untrusted_mcp_tool", "mcp_auth_regression", "agentic_change_without_proof",
    "github_ci_scope_expansion", "scanner_evidence_missing", "adr_incident", "trust_gap",
    "proof_failure", "unknown_finding")

# Owner categories (no real names).
OWNER_CATEGORIES: tuple[str, ...] = (
    "platform_team", "security_team", "appsec_team", "individual_engineer", "shared_service",
    "unknown")

# Remediation categories.
REMEDIATION_CATEGORIES: tuple[str, ...] = (
    "require_github_check",
    "require_proof_before_merge",
    "reduce_agent_scope",
    "expire_stale_authorization",
    "rotate_credential",
    "require_mcp_auth",
    "remove_untrusted_tool",
    "tighten_gateway_policy",
    "refresh_trust_evidence",
    "enable_adr_rule",
    "export_ticket_preview",
    "schedule_followup_snapshot",
    "unknown")

# Assessment run module sequence (existing systems reused).
RUN_MODULES: tuple[str, ...] = (
    "live", "change", "mcp_trust", "identity", "exposure", "control_tower", "evidence_router")

# Deployment profiles for the appliance.
DEPLOYMENT_PROFILE_BUCKETS: tuple[str, ...] = ("docker_compose", "local_process")


@dataclass(frozen=True, slots=True)
class PilotReasonCode:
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


PILOT_REASON_CODES: tuple[PilotReasonCode, ...] = (
    PilotReasonCode("PILOT_APPLIANCE_INIT_READY", "info", "pilot_ready",
                    "The pilot appliance workspace was initialized."),
    PilotReasonCode("PILOT_APPLIANCE_CONFIG_VALID", "info", "pilot_ready",
                    "The pilot appliance config validated (source-free, local-first)."),
    PilotReasonCode("PILOT_APPLIANCE_CONFIG_INVALID", "high", "pilot_blocked",
                    "The pilot appliance config failed validation."),
    PilotReasonCode("PILOT_COMPOSE_READY", "info", "pilot_ready",
                    "A self-hosted Docker Compose pilot package was generated."),
    PilotReasonCode("PILOT_COMPOSE_INVALID", "high", "pilot_blocked",
                    "The Docker Compose pilot package failed validation."),
    PilotReasonCode("PILOT_ENV_TEMPLATE_READY", "info", "pilot_ready",
                    "A source-free env template was generated (names only)."),
    PilotReasonCode("PILOT_ENV_INVALID", "high", "pilot_blocked",
                    "The env template failed validation."),
    PilotReasonCode("PILOT_HEALTH_READY", "info", "pilot_ready",
                    "The pilot appliance health report is ready."),
    PilotReasonCode("PILOT_HEALTH_BLOCKED", "high", "pilot_blocked",
                    "A blocking pilot appliance health issue was found."),
    PilotReasonCode("PILOT_FRESH_CLONE_READY", "info", "pilot_ready",
                    "A fresh-clone install test plan was generated."),
    PilotReasonCode("PILOT_FRESH_CLONE_FAILED", "high", "pilot_blocked",
                    "The fresh-clone install test plan reported a blocking issue."),
    PilotReasonCode("ASSESSMENT_INIT_READY", "info", "assessment_ready",
                    "The assessment workspace was initialized."),
    PilotReasonCode("ASSESSMENT_SCOPE_READY", "info", "assessment_ready",
                    "A source-free assessment scope was created."),
    PilotReasonCode("ASSESSMENT_SCOPE_INVALID", "high", "assessment_blocked",
                    "The assessment scope failed validation."),
    PilotReasonCode("ASSESSMENT_CONNECTION_PLAN_READY", "info", "assessment_ready",
                    "A source-free connection plan was generated."),
    PilotReasonCode("ASSESSMENT_CONNECTION_BLOCKED", "high", "assessment_blocked",
                    "A required evidence connector is missing."),
    PilotReasonCode("ASSESSMENT_RUN_READY", "info", "assessment_complete",
                    "The assessment run completed."),
    PilotReasonCode("ASSESSMENT_RUN_FAILED", "high", "assessment_blocked",
                    "The assessment run hit a blocking failure."),
    PilotReasonCode("ASSESSMENT_FINDINGS_READY", "info", "assessment_needs_review",
                    "Assessment findings were collected."),
    PilotReasonCode("ASSESSMENT_FINDINGS_EMPTY", "info", "assessment_complete",
                    "The assessment produced no findings."),
    PilotReasonCode("ASSESSMENT_REVIEW_READY", "info", "assessment_needs_review",
                    "A finding review state was generated."),
    PilotReasonCode("ASSESSMENT_REMEDIATION_READY", "info", "assessment_complete",
                    "A remediation roadmap was generated."),
    PilotReasonCode("ASSESSMENT_EVIDENCE_PACKAGE_READY", "info", "assessment_complete",
                    "A source-free assessment evidence package was generated."),
    PilotReasonCode("ASSESSMENT_PROOF_VALID", "info", "assessment_proof_valid",
                    "The assessment proof verified successfully."),
    PilotReasonCode("ASSESSMENT_PROOF_INVALID", "critical", "assessment_proof_invalid",
                    "The assessment proof failed verification."),
    PilotReasonCode("ASSESSMENT_REPORT_READY", "info", "assessment_complete",
                    "A buyer-ready assessment report was generated."),
    PilotReasonCode("ASSESSMENT_SECURITY_REVIEW_READY", "info", "assessment_complete",
                    "A security review package was generated."),
    PilotReasonCode("ASSESSMENT_SUCCESS_SUMMARY_READY", "info", "assessment_complete",
                    "A pilot success summary was generated."),
    PilotReasonCode("ASSESSMENT_RENEWAL_PROPOSAL_READY", "info", "assessment_complete",
                    "A continuous-monitoring renewal proposal was generated."),
    PilotReasonCode("PILOT_PRIVACY_VIOLATION", "critical", "pilot_blocked",
                    "A pilot/assessment artifact contained forbidden private content."),
    PilotReasonCode("PILOT_FAKE_CLAIM_REJECTED", "critical", "pilot_blocked",
                    "A pilot/assessment artifact made a forbidden fake claim."),
)

_BY_CODE = {r.code: r for r in PILOT_REASON_CODES}


def reason(code: str) -> PilotReasonCode | None:
    return _BY_CODE.get(code)


def is_reason(code: str) -> bool:
    return code in _BY_CODE


def state_for_reason(code: str) -> str:
    entry = _BY_CODE.get(code)
    return entry.default_state if entry else "pilot_insufficient_evidence"


_RISK_RANK: dict[str, int] = {
    "none": 0, "unknown": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


def risk_rank(bucket: str) -> int:
    return _RISK_RANK.get(bucket, 0)


def worst_bucket(buckets: tuple[str, ...], *, default: str = "unknown") -> str:
    known = [b for b in buckets if b in _RISK_RANK and b not in ("unknown", "none")]
    if not known:
        return default
    return max(known, key=lambda b: _RISK_RANK[b])


def count_bucket(value: int) -> str:
    if value <= 0:
        return "none"
    if value <= 2:
        return "few"
    if value <= 5:
        return "several"
    return "many"
