"""Coordinator prepare phase."""

from __future__ import annotations

from collections.abc import Mapping

from codetrials.exchange.common import hash_obj
from codetrials.transactions.coordinator.protocol import (
    PrepareRequest,
    PrepareResult,
    TransactionParticipant,
)
from codetrials.transactions.plans.graph import topological_order
from codetrials.transactions.plans.schema import TransactionPlan


def prepare_transaction(
    *,
    transaction_id: str,
    plan: TransactionPlan,
    plan_hash: str,
    participants: Mapping[str, TransactionParticipant],
    fingerprints: dict[str, str],
    requested_at: str,
) -> dict[str, PrepareResult]:
    by_id = {step.step_id: step for step in plan.steps}
    results: dict[str, PrepareResult] = {}
    for step_id in topological_order(plan):
        step = by_id[step_id]
        participant = participants.get(step.participant_id)
        if participant is None:
            results[step_id] = PrepareResult(
                step_id=step_id,
                participant_id=step.participant_id,
                status="failed",
                evidence_hash=hash_obj({"missing": step.participant_id}),
                reason_codes=["TRANSACTION_PARTICIPANT_UNAVAILABLE"],
            )
            continue
        request = PrepareRequest(
            transaction_id=transaction_id,
            plan_hash=plan_hash,
            step_id=step_id,
            participant_id=step.participant_id,
            authority_hash=plan.authority_hash,
            resource_hash=step.resource_hash,
            preconditions_hash=hash_obj(step.precondition_ids),
            reservation_hash=hash_obj({
                "step": step_id, "required": step.reservation_required
            }),
            idempotency_fingerprint=fingerprints[step_id],
            requested_at=requested_at,
        )
        results[step_id] = participant.prepare(request)
    return results
