"""Trust Center decision states and canonical vocabularies (v2.6).

The Trust Center does not introduce a new access/detection decision taxonomy — it reuses the
Gateway/Enterprise/Red Team/ADR reason codes for control decisions and evidence. This module adds
trust lifecycle states, governance-inventory/control/framework categories, trust-score dimensions,
and the ``TRUST_*`` reason codes. Public-safe: codes and categories only. Nothing here is a
compliance or certification claim.
"""

from __future__ import annotations

from dataclasses import dataclass

# Trust lifecycle and posture states.
TRUST_STATES: tuple[str, ...] = (
    "trust_ready",
    "trust_evidence_indexed",
    "trust_evidence_missing",
    "trust_evidence_stale",
    "trust_inventory_complete",
    "trust_inventory_partial",
    "trust_controls_mapped",
    "trust_controls_gap",
    "trust_framework_mapped",
    "trust_framework_gap",
    "trust_score_high",
    "trust_score_medium",
    "trust_score_low",
    "trust_score_unknown",
    "trust_center_ready",
    "trust_center_incomplete",
    "trust_proof_valid",
    "trust_proof_invalid",
    "trust_report_ready",
)

# Governance inventory categories.
INVENTORY_CATEGORIES: tuple[str, ...] = (
    "agent",
    "tool",
    "mcp_server",
    "skill_package",
    "workgraph",
    "github_integration",
    "ci_workflow",
    "credential_scope",
    "data_label",
    "policy",
    "control",
    "incident",
    "redteam_suite",
    "adr_detection",
    "audit_log",
    "proof",
    "unknown",
)

# Control categories.
CONTROL_CATEGORIES: tuple[str, ...] = (
    "agent_inventory_control",
    "agent_owner_control",
    "approved_agent_control",
    "tool_inventory_control",
    "mcp_attestation_control",
    "mcp_auth_control",
    "credential_scope_control",
    "credential_revocation_control",
    "dataflow_control",
    "human_approval_control",
    "skillchain_signature_control",
    "skillchain_revocation_control",
    "workgraph_oversight_control",
    "gateway_enforcement_control",
    "adr_monitoring_control",
    "redteam_validation_control",
    "incident_response_control",
    "audit_log_integrity_control",
    "proof_verification_control",
    "policy_exception_control",
    "evidence_freshness_control",
)

# Framework categories (readiness/mapping only — never certification).
FRAMEWORK_CATEGORIES: tuple[str, ...] = (
    "iso_42001",
    "nist_ai_rmf",
    "eu_ai_act_readiness",
    "soc2_ai_agent_controls",
    "owasp_llm_agentic_risks",
    "csa_maestro_agentic_ai",
    "internal_ai_policy",
    "customer_security_review",
    "vendor_risk",
    "privacy_review",
)

# Evidence categories and source systems.
EVIDENCE_CATEGORIES: tuple[str, ...] = (
    "proof", "audit_log", "policy", "report", "readiness", "incident", "unknown",
)
SOURCE_SYSTEMS: tuple[str, ...] = (
    "adr", "gateway", "enterprise", "redteam", "skillchain", "workgraph", "agentops", "unknown",
)

# Trust score dimensions (buckets only).
SCORE_DIMENSIONS: tuple[str, ...] = (
    "inventory_coverage",
    "policy_coverage",
    "gateway_enforcement_coverage",
    "adr_monitoring_coverage",
    "redteam_validation_coverage",
    "skillchain_governance_coverage",
    "workgraph_oversight_coverage",
    "credential_governance",
    "dataflow_governance",
    "human_oversight",
    "audit_integrity",
    "evidence_freshness",
    "incident_response_readiness",
    "framework_mapping_coverage",
    "questionnaire_readiness",
)

# Gap categories.
GAP_CATEGORIES: tuple[str, ...] = (
    "missing_agent_inventory",
    "missing_agent_owner",
    "missing_tool_attestation",
    "missing_mcp_auth_evidence",
    "missing_credential_policy",
    "missing_credential_revocation_evidence",
    "missing_dataflow_rule",
    "missing_human_approval_tier",
    "missing_skillchain_signature",
    "missing_redteam_validation",
    "missing_adr_monitoring",
    "missing_incident_response_evidence",
    "missing_audit_log_verification",
    "missing_proof_verification",
    "stale_evidence",
    "unknown_assets",
)

# Questionnaire profiles.
QUESTIONNAIRE_PROFILES: tuple[str, ...] = (
    "customer-security-review",
    "vendor-risk",
    "ai-governance",
    "privacy-review",
    "regulated-fintech",
    "internal-board-review",
    "security-architecture-review",
)

# Buckets used everywhere (never numeric precision).
FRESHNESS_BUCKETS: tuple[str, ...] = ("fresh", "current", "stale", "unknown")
SCORE_BUCKETS: tuple[str, ...] = ("high", "medium", "low", "unknown")
COVERAGE_BUCKETS: tuple[str, ...] = ("high", "medium", "low", "unknown")
CONFIDENCE_BUCKETS: tuple[str, ...] = ("low", "medium", "high")
CONTROL_STATUSES: tuple[str, ...] = ("satisfied", "partial", "missing", "stale", "unknown")
PROOF_STATUSES: tuple[str, ...] = ("valid", "invalid", "missing", "unknown")
SEVERITIES: tuple[str, ...] = ("info", "low", "medium", "high", "critical")


@dataclass(frozen=True, slots=True)
class TrustReasonCode:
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


TRUST_REASON_CODES: tuple[TrustReasonCode, ...] = (
    TrustReasonCode(
        "TRUST_EVIDENCE_INDEXED", "info", "trust_evidence_indexed",
        "Evidence was indexed and linked by hash."),
    TrustReasonCode(
        "TRUST_EVIDENCE_MISSING", "high", "trust_evidence_missing",
        "Required evidence is missing for this control or framework mapping."),
    TrustReasonCode(
        "TRUST_EVIDENCE_STALE", "medium", "trust_evidence_stale",
        "Evidence exists but is older than the configured freshness window."),
    TrustReasonCode(
        "TRUST_INVENTORY_PARTIAL", "medium", "trust_inventory_partial",
        "Governance inventory is incomplete or has unknown assets."),
    TrustReasonCode(
        "TRUST_CONTROL_GAP", "high", "trust_controls_gap",
        "A required control has insufficient implementation or evidence."),
    TrustReasonCode(
        "TRUST_FRAMEWORK_GAP", "high", "trust_framework_gap",
        "A framework objective lacks mapped evidence."),
    TrustReasonCode(
        "TRUST_PROOF_VALID", "info", "trust_proof_valid",
        "Trust proof verified successfully."),
    TrustReasonCode(
        "TRUST_PROOF_INVALID", "critical", "trust_proof_invalid",
        "Trust proof failed verification."),
    TrustReasonCode(
        "TRUST_QUESTIONNAIRE_INSUFFICIENT_EVIDENCE", "medium", "trust_controls_gap",
        "Questionnaire answer cannot be fully supported by available evidence."),
    TrustReasonCode(
        "TRUST_CENTER_READY", "info", "trust_center_ready",
        "Customer-facing Trust Center package is ready."),
)

_BY_CODE = {r.code: r for r in TRUST_REASON_CODES}


def reason(code: str) -> TrustReasonCode | None:
    return _BY_CODE.get(code)


def is_reason(code: str) -> bool:
    return code in _BY_CODE


def decision_for_reason(code: str) -> str:
    entry = _BY_CODE.get(code)
    return entry.default_decision if entry else "trust_controls_gap"


_SCORE_RANK: dict[str, int] = {"unknown": 0, "low": 1, "medium": 2, "high": 3}


def score_rank(bucket: str) -> int:
    return _SCORE_RANK.get(bucket, 0)


def worst_score_bucket(buckets: tuple[str, ...], *, default: str = "unknown") -> str:
    """Return the weakest (lowest) score bucket; unknown is treated as weakest known signal."""
    known = [b for b in buckets if b in _SCORE_RANK and b != "unknown"]
    if not known:
        return default
    return min(known, key=lambda b: _SCORE_RANK[b])
