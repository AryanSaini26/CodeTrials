"""Idempotent compensation execution with explicit partial outcomes."""

from __future__ import annotations

from typing import Literal, Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj
from codetrials.transactions.compensation.schema import (
    CompensationContract,
    CompensationPlan,
)


class CompensationExecution(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    original_step_id: str
    status: Literal["compensated", "failed", "approval_required", "expired"]
    effect_hash: str
    evidence_hash: str
    reason_codes: list[str]


@runtime_checkable
class CompensationParticipant(Protocol):
    def compensate(
        self, contract: CompensationContract, idempotency_key: str
    ) -> CompensationExecution: ...


class FixtureCompensationParticipant:
    def __init__(self, *, fail_steps: set[str] | None = None) -> None:
        self.fail_steps = fail_steps or set()

    def compensate(
        self, contract: CompensationContract, idempotency_key: str
    ) -> CompensationExecution:
        failed = contract.original_step_id in self.fail_steps
        return CompensationExecution(
            original_step_id=contract.original_step_id,
            status="failed" if failed else "compensated",
            effect_hash=(
                ""
                if failed
                else hash_obj({
                    "contract": contract.contract_id,
                    "idempotency_key": idempotency_key,
                })
            ),
            evidence_hash=hash_obj({
                "contract": contract.contract_id,
                "failed": failed,
            }),
            reason_codes=[
                "TRANSACTION_COMPENSATION_FAILED"
                if failed
                else "TRANSACTION_COMPENSATION_CONFIRMED"
            ],
        )


def execute_compensation(
    plan: CompensationPlan,
    participants: dict[str, CompensationParticipant],
    *,
    approvals: set[str],
    now: str,
    prior_results: dict[str, CompensationExecution] | None = None,
) -> tuple[str, dict[str, CompensationExecution]]:
    by_step = {contract.original_step_id: contract for contract in plan.contracts}
    results = dict(prior_results or {})
    for step_id in plan.execution_order:
        previous = results.get(step_id)
        if previous and previous.status == "compensated":
            continue
        contract = by_step[step_id]
        if now >= contract.expires_at:
            results[step_id] = _local_result(contract, "expired")
            continue
        if contract.human_approval_required and step_id not in approvals:
            results[step_id] = _local_result(contract, "approval_required")
            continue
        participant = participants.get(contract.participant_id)
        if participant is None:
            results[step_id] = _local_result(contract, "failed")
            continue
        key = hash_obj({
            "transaction_id": plan.transaction_id,
            "contract_id": contract.contract_id,
            "plan_hash": plan.plan_hash,
        })
        results[step_id] = participant.compensate(contract, key)
    all_compensated = (
        len(results) == len(plan.execution_order)
        and all(value.status == "compensated" for value in results.values())
    )
    if all_compensated and not plan.irreversible_step_ids:
        return "compensated", results
    return "compensation_partial", results


def _local_result(
    contract: CompensationContract,
    status: Literal["failed", "approval_required", "expired"],
) -> CompensationExecution:
    return CompensationExecution(
        original_step_id=contract.original_step_id,
        status=status,
        effect_hash="",
        evidence_hash=hash_obj({"contract": contract.contract_id, "status": status}),
        reason_codes=[
            "TRANSACTION_COMPENSATION_FAILED"
            if status == "failed"
            else (
                "TRANSACTION_APPROVAL_MISSING"
                if status == "approval_required"
                else "TRANSACTION_COMPENSATION_UNAVAILABLE"
            )
        ],
    )
