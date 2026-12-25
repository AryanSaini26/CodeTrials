"""Agentic Change Assurance decision states and canonical vocabularies (v3.3).

Change assurance does not introduce a new access/detection taxonomy — it reuses every other area's
reason codes and adds change-lifecycle states, recommendation states, scanner categories, and the
``CHANGE_*`` reason codes. Public-safe: codes, categories, and buckets only.
"""

from __future__ import annotations

from dataclasses import dataclass

# Policy decision states.
CHANGE_STATES: tuple[str, ...] = (
    "change_approved_with_evidence",
    "change_requires_review",
    "change_blocked_until_fixed",
    "change_insufficient_evidence",
    "change_evidence_invalid",
    "change_scanner_evidence_missing",
    "change_context_missing",
    "change_proof_valid",
    "change_proof_invalid",
)

# Recommendation states (the human-facing verdict).
RECOMMENDATION_STATES: tuple[str, ...] = (
    "approve_with_evidence",
    "require_human_review",
    "block_until_fixed",
    "insufficient_evidence",
)

# recommendation -> policy decision state.
RECOMMENDATION_TO_STATE: dict[str, str] = {
    "approve_with_evidence": "change_approved_with_evidence",
    "require_human_review": "change_requires_review",
    "block_until_fixed": "change_blocked_until_fixed",
    "insufficient_evidence": "change_insufficient_evidence",
}

# External scanner categories CodeTrials ingests as evidence (never runs).
SCANNER_CATEGORIES: tuple[str, ...] = (
    "snyk",
    "sonarqube",
    "semgrep",
    "github_code_scanning",
    "codeql",
    "dependabot",
    "other",
    "unknown",
)

# Scanner status buckets.
SCANNER_STATUS_BUCKETS: tuple[str, ...] = (
    "passed",
    "failed",
    "warning",
    "error",
    "missing",
    "unknown",
)

# Change type categories.
CHANGE_TYPE_CATEGORIES: tuple[str, ...] = (
    "feature",
    "bugfix",
    "refactor",
    "dependency_update",
    "config_change",
    "ci_change",
    "docs",
    "unknown",
)

# Conflict dimensions (co-active agent change risk).
CONFLICT_DIMENSIONS: tuple[str, ...] = (
    "same_agent_overlap",
    "cross_agent_overlap",
    "dependency_conflict",
    "ci_conflict",
    "review_collision",
    "merge_order_risk",
)

# Buckets (never numeric precision).
RISK_BUCKETS: tuple[str, ...] = ("low", "medium", "high", "critical", "unknown")
SEVERITY_BUCKETS: tuple[str, ...] = ("low", "medium", "high", "critical", "unknown")
SIZE_BUCKETS: tuple[str, ...] = ("small", "medium", "large", "very_large", "unknown")
COUNT_BUCKETS: tuple[str, ...] = ("none", "few", "several", "many", "unknown")
FRESHNESS_BUCKETS: tuple[str, ...] = ("fresh", "current", "stale", "unknown")
CI_STATUS_BUCKETS: tuple[str, ...] = ("passed", "failed", "pending", "unknown")
REVIEW_STATUS_BUCKETS: tuple[str, ...] = ("approved", "changes_requested", "pending", "unknown")
PROOF_STATUSES: tuple[str, ...] = ("valid", "invalid", "missing", "unknown")
CONFIDENCE_BUCKETS: tuple[str, ...] = ("low", "medium", "high")
SEVERITIES: tuple[str, ...] = ("info", "low", "medium", "high", "critical")


@dataclass(frozen=True, slots=True)
class ChangeReasonCode:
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


CHANGE_REASON_CODES: tuple[ChangeReasonCode, ...] = (
    ChangeReasonCode(
        "CHANGE_RECORD_INGESTED", "info", "change_requires_review",
        "A source-free agentic change record was ingested."),
    ChangeReasonCode(
        "CHANGE_RECORD_INVALID", "high", "change_evidence_invalid",
        "The change record failed validation."),
    ChangeReasonCode(
        "CHANGE_SCANNER_EVIDENCE_READY", "info", "change_requires_review",
        "External scanner evidence was ingested as source-free status."),
    ChangeReasonCode(
        "CHANGE_SCANNER_EVIDENCE_MISSING", "medium", "change_scanner_evidence_missing",
        "No scanner evidence is available for this change."),
    ChangeReasonCode(
        "CHANGE_CONTEXT_LINKED", "info", "change_requires_review",
        "Agentic context was linked to existing CodeTrials artifacts."),
    ChangeReasonCode(
        "CHANGE_CONTEXT_MISSING", "medium", "change_context_missing",
        "Required agentic context is missing."),
    ChangeReasonCode(
        "CHANGE_CONFLICT_RISK_READY", "info", "change_requires_review",
        "Co-active agent change risk was analyzed."),
    ChangeReasonCode(
        "CHANGE_POLICY_APPROVED", "info", "change_approved_with_evidence",
        "The change has enough evidence to approve."),
    ChangeReasonCode(
        "CHANGE_POLICY_REVIEW_REQUIRED", "medium", "change_requires_review",
        "The change requires human review."),
    ChangeReasonCode(
        "CHANGE_POLICY_BLOCKED", "high", "change_blocked_until_fixed",
        "The change is blocked until issues are fixed."),
    ChangeReasonCode(
        "CHANGE_POLICY_INSUFFICIENT_EVIDENCE", "medium", "change_insufficient_evidence",
        "There is not enough evidence to decide."),
    ChangeReasonCode(
        "CHANGE_EVIDENCE_BUNDLE_READY", "info", "change_requires_review",
        "The agentic change evidence bundle is ready."),
    ChangeReasonCode(
        "CHANGE_PROOF_VALID", "info", "change_proof_valid",
        "The change assurance proof verified successfully."),
    ChangeReasonCode(
        "CHANGE_PROOF_INVALID", "critical", "change_proof_invalid",
        "The change assurance proof failed verification."),
    ChangeReasonCode(
        "CHANGE_PUBLIC_ARTIFACT_READY", "info", "change_requires_review",
        "A public-safe change artifact was generated."),
    ChangeReasonCode(
        "CHANGE_PRIVACY_VIOLATION", "critical", "change_evidence_invalid",
        "A change artifact contained forbidden private content."),
)

_BY_CODE = {r.code: r for r in CHANGE_REASON_CODES}


def reason(code: str) -> ChangeReasonCode | None:
    return _BY_CODE.get(code)


def is_reason(code: str) -> bool:
    return code in _BY_CODE


def decision_for_reason(code: str) -> str:
    entry = _BY_CODE.get(code)
    return entry.default_decision if entry else "change_insufficient_evidence"


_RISK_RANK: dict[str, int] = {"unknown": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


def risk_rank(bucket: str) -> int:
    return _RISK_RANK.get(bucket, 0)


def worst_risk_bucket(buckets: tuple[str, ...], *, default: str = "unknown") -> str:
    """Return the highest (worst) risk bucket across the inputs."""
    known = [b for b in buckets if b in _RISK_RANK and b != "unknown"]
    if not known:
        return default
    return max(known, key=lambda b: _RISK_RANK[b])
