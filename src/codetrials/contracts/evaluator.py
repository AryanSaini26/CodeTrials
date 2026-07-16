"""Objective evaluator (Trial 026).

Given a compiled objective step and the adapter's source-free evidence summary, produce a
deterministic objective result: status, severity/confidence/freshness buckets, reason codes,
evidence hashes, and whether remediation is required. The evaluator reasons only over source-free
buckets and proof states — it never inspects raw content and never re-runs detection.
"""

from __future__ import annotations

from typing import cast

from codetrials.contracts.adapters import EvidenceSummary
from codetrials.contracts.reasons import risk_rank

_STALE = {"stale", "expired", "missing"}


def evaluate_objective(step: object, evidence: EvidenceSummary | None) -> dict[str, object]:
    """Evaluate one objective from its compiled step and evidence summary."""
    data = cast("dict[str, object]", step) if isinstance(step, dict) else {}
    objective_id = str(data.get("objective_id", "unknown"))
    category = str(data.get("category", "unknown"))
    supported = bool(data.get("supported", True))

    if not supported:
        return _result(objective_id, category, "not_applicable", "none", "unknown", "missing",
                       ["CONTRACT_EVIDENCE_MISSING"], [], remediation=False)
    if evidence is None or not evidence.present:
        return _result(objective_id, category, "insufficient_evidence", "medium", "unknown",
                       "missing", ["CONTRACT_EVIDENCE_MISSING"], [], remediation=False)
    if evidence.proof_status_bucket == "invalid":
        return _result(objective_id, category, "breached", "high", evidence.confidence_bucket,
                       evidence.freshness_bucket, ["CONTRACT_PROOF_INVALID"],
                       [evidence.artifact_hash], remediation=True)
    if evidence.freshness_bucket in _STALE:
        return _result(objective_id, category, "insufficient_evidence", "medium",
                       evidence.confidence_bucket, evidence.freshness_bucket,
                       ["CONTRACT_EVIDENCE_STALE"], [evidence.artifact_hash], remediation=False)

    rank = risk_rank(evidence.risk_bucket)
    if rank >= risk_rank("critical"):
        status, reason, remediation = "breached", "CONTRACT_OBJECTIVE_BREACHED", True
    elif rank >= risk_rank("high"):
        status, reason, remediation = "at_risk", "CONTRACT_OBJECTIVE_AT_RISK", True
    else:
        status, reason, remediation = "met", "CONTRACT_OBJECTIVE_MET", False
    severity = evidence.risk_bucket if evidence.risk_bucket != "unknown" else "low"
    return _result(objective_id, category, status, severity, evidence.confidence_bucket,
                   evidence.freshness_bucket, [reason], [evidence.artifact_hash],
                   remediation=remediation)


def _result(
    objective_id: str, category: str, status: str, severity: str, confidence: str,
    freshness: str, reason_codes: list[str], evidence_hashes: list[str], *, remediation: bool,
) -> dict[str, object]:
    return {
        "objective_id": objective_id,
        "category": category,
        "status": status,
        "severity_bucket": severity,
        "confidence_bucket": confidence,
        "evidence_freshness": freshness,
        "reason_codes": reason_codes,
        "evidence_hashes": [h for h in evidence_hashes if h and h != "unknown"],
        "remediation_required": remediation,
    }
