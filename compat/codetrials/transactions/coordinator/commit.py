"""Coordinator commit phase and partial-commit detection."""

from __future__ import annotations

from collections.abc import Mapping

from codetrials.exchange.common import hash_obj
from codetrials.transactions.coordinator.protocol import (
    CommitRequest,
    CommitResult,
    PrepareResult,
    TransactionParticipant,
)
from codetrials.transactions.coordinator.scheduler import commit_batches
from codetrials.transactions.plans.schema import TransactionPlan


def commit_prepared(
    *,
    transaction_id: str,
    plan: TransactionPlan,
    plan_hash: str,
    participants: Mapping[str, TransactionParticipant],
    prepared: dict[str, PrepareResult],
    fingerprints: dict[str, str],
    permit_hashes: dict[str, str],
    approvals: set[str],
    requested_at: str,
) -> dict[str, CommitResult]:
    by_id = {step.step_id: step for step in plan.steps}
    results: dict[str, CommitResult] = {}
    for batch in commit_batches(plan):
        for step_id in batch:
            step = by_id[step_id]
            preparation = prepared.get(step_id)
            if step.approval_required and step_id not in approvals:
                results[step_id] = _failure(
                    step_id, step.participant_id, "TRANSACTION_APPROVAL_MISSING"
                )
                continue
            if preparation is None or preparation.status == "failed":
                results[step_id] = _failure(
                    step_id, step.participant_id, "TRANSACTION_PREPARE_FAILED"
                )
                continue
            if preparation.status == "prepared" and requested_at >= preparation.token_expires_at:
                results[step_id] = _failure(
                    step_id, step.participant_id, "TRANSACTION_PREPARE_TOKEN_EXPIRED"
                )
                continue
            participant = participants.get(step.participant_id)
            if participant is None:
                results[step_id] = _failure(
                    step_id, step.participant_id, "TRANSACTION_PARTICIPANT_UNAVAILABLE"
                )
                continue
            result = participant.commit(CommitRequest(
                transaction_id=transaction_id,
                plan_hash=plan_hash,
                step_id=step_id,
                participant_id=step.participant_id,
                prepare_token=preparation.prepare_token,
                idempotency_fingerprint=fingerprints[step_id],
                permit_hash=permit_hashes[step_id],
                requested_at=requested_at,
            ))
            results[step_id] = result
            if result.status in {"failed_after_possible_effect", "outcome_unknown"}:
                break
    return results


def detect_partial_commit(
    plan: TransactionPlan, results: dict[str, CommitResult]
) -> bool:
    statuses = {result.status for result in results.values()}
    return "committed" in statuses and (
        len(results) < len(plan.steps) or statuses != {"committed"}
    )


def _failure(step_id: str, participant_id: str, reason: str) -> CommitResult:
    return CommitResult(
        step_id=step_id,
        participant_id=participant_id,
        status="failed_before_effect",
        evidence_hash=hash_obj({"step": step_id, "reason": reason}),
        reason_codes=[reason],
    )
