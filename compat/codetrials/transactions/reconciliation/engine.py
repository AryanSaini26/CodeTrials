"""Conservative reconciliation decision engine."""

from __future__ import annotations

from codetrials.transactions.reconciliation.outcomes import (
    OutcomeCategory,
    ReconciliationDecision,
    ReconciliationEvidence,
)


def reconcile_outcome(evidence: ReconciliationEvidence) -> ReconciliationDecision:
    outcome = _classify(evidence)
    retry_allowed = outcome in {"definitely_not_applied", "duplicate_prevented"}
    finalization_allowed = outcome in {
        "definitely_applied",
        "duplicate_prevented",
        "compensated",
    }
    uncertain = outcome in {
        "unknown",
        "participant_unreachable",
        "partially_applied",
        "professional_or_operator_review_required",
    }
    return ReconciliationDecision(
        transaction_id=evidence.transaction_id,
        step_id=evidence.step_id,
        outcome=outcome,
        retry_allowed=retry_allowed,
        finalization_allowed=finalization_allowed,
        evidence_hashes=[evidence.evidence_hash],
        reason_codes=["TRANSACTION_EFFECT_OUTCOME_UNKNOWN"] if uncertain else [],
    )


def _classify(evidence: ReconciliationEvidence) -> OutcomeCategory:
    if not evidence.reachable:
        return "participant_unreachable"
    if evidence.compensation_confirmed:
        return "compensated"
    if evidence.duplicate_prevented:
        return "duplicate_prevented"
    if evidence.partial_indicators:
        return "partially_applied"
    if evidence.observed_effect_hash and evidence.observed_state_category == "applied":
        return "definitely_applied"
    if not evidence.observed_effect_hash and evidence.observed_state_category == "not_applied":
        return "definitely_not_applied"
    if evidence.observed_state_category == "operator_review":
        return "professional_or_operator_review_required"
    return "unknown"

