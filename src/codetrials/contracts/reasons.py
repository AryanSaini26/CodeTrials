"""Assurance Contract decision states, vocabularies, and reason codes (v4.1).

Public-safe: codes, categories, and buckets only. The contract layer composes existing subsystem
evidence — these vocabularies describe assurance outcomes, never re-implement detection.
"""

from __future__ import annotations

from dataclasses import dataclass

# Objective result statuses.
OBJECTIVE_STATUSES: tuple[str, ...] = (
    "met", "at_risk", "breached", "insufficient_evidence", "not_applicable")

# Aggregate contract statuses.
CONTRACT_STATUSES: tuple[str, ...] = (
    "healthy", "at_risk", "breached", "insufficient_evidence", "expired")

# Approval categories (no personal identities).
APPROVAL_CATEGORIES: tuple[str, ...] = (
    "buyer_approved", "provider_approved", "jointly_approved", "draft", "rejected", "expired")

# Exception / remediation state categories.
REMEDIATION_STATUSES: tuple[str, ...] = (
    "planned", "in_progress", "blocked", "completed", "overdue", "accepted_exception")

RISK_ACCEPTANCE_BUCKETS: tuple[str, ...] = ("low", "medium", "high", "unknown")

# Escalation recommendations.
ESCALATIONS: tuple[str, ...] = (
    "no_action", "review", "remediation_due", "executive_attention", "scope_reassessment",
    "contract_review")

# Trend categories.
TREND_CATEGORIES: tuple[str, ...] = (
    "improved", "unchanged", "degraded", "newly_breached", "recovered", "evidence_became_stale",
    "evidence_restored")

# Renewal states.
RENEWAL_STATES: tuple[str, ...] = (
    "strong_candidate", "candidate", "needs_review", "not_ready", "insufficient_evidence")

# Buckets.
SEVERITY_BUCKETS: tuple[str, ...] = ("none", "low", "medium", "high", "critical", "unknown")
CONFIDENCE_BUCKETS: tuple[str, ...] = ("low", "medium", "high", "unknown")
FRESHNESS_BUCKETS: tuple[str, ...] = ("fresh", "current", "stale", "expired", "missing", "unknown")
RISK_BUCKETS: tuple[str, ...] = ("low", "medium", "high", "critical", "unknown")
PROOF_STATUS_BUCKETS: tuple[str, ...] = ("valid", "invalid", "missing", "unknown")
COUNT_BUCKETS: tuple[str, ...] = ("none", "few", "several", "many", "unknown")

# Scope buckets.
REPOSITORY_COUNT_BUCKETS: tuple[str, ...] = ("0", "1-5", "6-20", "21-100", "100+")
TEAM_COUNT_BUCKETS: tuple[str, ...] = ("1", "2-5", "6-20", "20+")
AGENT_COUNT_BUCKETS: tuple[str, ...] = ("1-3", "4-10", "11-50", "50+")
SURFACES: tuple[str, ...] = ("github", "mcp", "ci", "identity", "exposure", "gateway", "adr")

# Evidence adapters (existing systems, never rebuilt).
EVIDENCE_ADAPTERS: tuple[str, ...] = (
    "assessment", "control_tower", "identity", "mcp_trust", "exposure", "change", "live",
    "gateway", "adr", "trust", "evidence_router")

# Review frequencies.
FREQUENCIES: tuple[str, ...] = ("daily", "weekly", "monthly", "quarterly")

# Contract profiles (templates, not compliance claims).
CONTRACT_PROFILES: tuple[str, ...] = (
    "assessment-conversion",
    "continuous-assurance",
    "github-only",
    "github-mcp-ci",
    "security-sensitive",
    "regulated-fintech-readiness",
    "startup",
    "enterprise",
)


@dataclass(frozen=True, slots=True)
class ContractReasonCode:
    code: str
    severity: str
    default_status: str
    description: str

    def to_dict(self) -> dict[str, object]:
        return {
            "code": self.code,
            "severity": self.severity,
            "default_status": self.default_status,
            "description": self.description,
        }


CONTRACT_REASON_CODES: tuple[ContractReasonCode, ...] = (
    ContractReasonCode("CONTRACT_OBJECTIVE_MET", "info", "met",
                       "An assurance objective is met."),
    ContractReasonCode("CONTRACT_OBJECTIVE_AT_RISK", "medium", "at_risk",
                       "An assurance objective is at risk."),
    ContractReasonCode("CONTRACT_OBJECTIVE_BREACHED", "high", "breached",
                       "An assurance objective is breached."),
    ContractReasonCode("CONTRACT_EVIDENCE_MISSING", "medium", "insufficient_evidence",
                       "Required evidence for an objective is missing."),
    ContractReasonCode("CONTRACT_EVIDENCE_STALE", "medium", "insufficient_evidence",
                       "Evidence for an objective is stale."),
    ContractReasonCode("CONTRACT_PROOF_INVALID", "critical", "breached",
                       "A source evidence proof failed verification."),
    ContractReasonCode("CONTRACT_EXCEPTION_ACTIVE", "info", "at_risk",
                       "An accepted-risk exception is active for an objective."),
    ContractReasonCode("CONTRACT_REMEDIATION_OVERDUE", "high", "breached",
                       "A remediation commitment is overdue."),
    ContractReasonCode("CONTRACT_SCOPE_CHANGED", "medium", "at_risk",
                       "The contract scope changed between versions."),
    ContractReasonCode("CONTRACT_TERM_EXPIRED", "high", "expired",
                       "The contract term has expired."),
    ContractReasonCode("CONTRACT_INIT_READY", "info", "healthy",
                       "The contracts workspace was initialized."),
    ContractReasonCode("CONTRACT_CONFIG_INVALID", "high", "insufficient_evidence",
                       "The contracts config failed validation."),
    ContractReasonCode("CONTRACT_SCHEMA_INVALID", "high", "insufficient_evidence",
                       "The contract failed schema validation."),
    ContractReasonCode("CONTRACT_COMPILED", "info", "healthy",
                       "The contract compiled into a deterministic evaluation plan."),
    ContractReasonCode("CONTRACT_RUN_READY", "info", "healthy",
                       "An assurance evaluation completed."),
    ContractReasonCode("CONTRACT_PROOF_VALID", "info", "healthy",
                       "The assurance proof verified successfully."),
    ContractReasonCode("CONTRACT_RENEWAL_READY", "info", "healthy",
                       "The contract is renewal-ready."),
    ContractReasonCode("CONTRACT_PRIVACY_VIOLATION", "critical", "insufficient_evidence",
                       "A contract artifact contained forbidden private content."),
    ContractReasonCode("CONTRACT_FAKE_CLAIM_REJECTED", "critical", "insufficient_evidence",
                       "A contract artifact made a forbidden fake claim."),
)

_BY_CODE = {r.code: r for r in CONTRACT_REASON_CODES}


def reason(code: str) -> ContractReasonCode | None:
    return _BY_CODE.get(code)


def is_reason(code: str) -> bool:
    return code in _BY_CODE


def status_for_reason(code: str) -> str:
    entry = _BY_CODE.get(code)
    return entry.default_status if entry else "insufficient_evidence"


_RISK_RANK: dict[str, int] = {
    "none": 0, "unknown": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


def risk_rank(bucket: str) -> int:
    return _RISK_RANK.get(bucket, 0)


_STATUS_RANK: dict[str, int] = {
    "met": 0, "not_applicable": 0, "insufficient_evidence": 1, "at_risk": 2, "breached": 3}


def worst_status(statuses: tuple[str, ...]) -> str:
    """Return the worst objective status, mapped to an aggregate contract status."""
    if not statuses:
        return "insufficient_evidence"
    worst = max(statuses, key=lambda s: _STATUS_RANK.get(s, 1))
    return {
        "breached": "breached",
        "at_risk": "at_risk",
        "insufficient_evidence": "insufficient_evidence",
        "met": "healthy",
        "not_applicable": "healthy",
    }.get(worst, "insufficient_evidence")


def count_bucket(value: int) -> str:
    if value <= 0:
        return "none"
    if value <= 2:
        return "few"
    if value <= 5:
        return "several"
    return "many"
