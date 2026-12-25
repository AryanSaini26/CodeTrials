"""Abort prepared participant state."""

from __future__ import annotations

from collections.abc import Mapping

from codetrials.transactions.coordinator.protocol import (
    AbortRequest,
    AbortResult,
    PrepareResult,
    TransactionParticipant,
)


def abort_prepared(
    *,
    transaction_id: str,
    plan_hash: str,
    participants: Mapping[str, TransactionParticipant],
    prepared: dict[str, PrepareResult],
    requested_at: str,
) -> dict[str, AbortResult]:
    results: dict[str, AbortResult] = {}
    for step_id, preparation in sorted(prepared.items()):
        participant = participants.get(preparation.participant_id)
        if preparation.status != "prepared" or participant is None:
            continue
        results[step_id] = participant.abort(AbortRequest(
            transaction_id=transaction_id,
            plan_hash=plan_hash,
            step_id=step_id,
            participant_id=preparation.participant_id,
            prepare_token=preparation.prepare_token,
            requested_at=requested_at,
        ))
    return results
