"""Operator resolution workflow for outcomes automation cannot prove."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj
from codetrials.transactions.reconciliation.outcomes import ReconciliationDecision


class OperatorResolution(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    transaction_id: str
    step_id: str
    operator_hash: str
    resolution_category: str
    evidence_hashes: list[str]
    resolved_at: str
    resolution_hash: str


def resolve_by_operator(
    decision: ReconciliationDecision,
    *,
    operator_hash: str,
    resolution_category: str,
    additional_evidence_hashes: list[str],
    resolved_at: str,
) -> OperatorResolution:
    if decision.outcome not in {
        "unknown",
        "participant_unreachable",
        "partially_applied",
        "professional_or_operator_review_required",
    }:
        raise ValueError("operator resolution is reserved for uncertain outcomes")
    values = {
        "transaction_id": decision.transaction_id,
        "step_id": decision.step_id,
        "operator_hash": operator_hash,
        "resolution_category": resolution_category,
        "evidence_hashes": sorted(set(additional_evidence_hashes)),
        "resolved_at": resolved_at,
    }
    return OperatorResolution(
        transaction_id=decision.transaction_id,
        step_id=decision.step_id,
        operator_hash=operator_hash,
        resolution_category=resolution_category,
        evidence_hashes=sorted(set(additional_evidence_hashes)),
        resolved_at=resolved_at,
        resolution_hash=hash_obj(values),
    )
