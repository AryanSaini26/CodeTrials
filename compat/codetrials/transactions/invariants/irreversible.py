"""Fail-closed gates for irreversible transaction steps."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.signing import SigningProvider
from codetrials.transactions.invariants.approval import (
    TransactionApproval,
    verify_approval,
)
from codetrials.transactions.plans.schema import PlanStep


class IrreversibleGateResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    allowed: bool
    reason_codes: list[str]
    approval_id: str = ""


def gate_irreversible_step(
    step: PlanStep,
    *,
    plan_hash: str,
    approvals: list[TransactionApproval],
    providers: dict[str, SigningProvider],
    now: str,
    satisfied_conditions: set[str],
) -> IrreversibleGateResult:
    if step.effect_class != "irreversible":
        return IrreversibleGateResult(allowed=True, reason_codes=[])
    for approval in approvals:
        provider = providers.get(str(approval.signer.get("key_id", "")))
        if provider and verify_approval(
            approval,
            provider,
            plan_hash=plan_hash,
            step_id=step.step_id,
            now=now,
            satisfied_conditions=satisfied_conditions,
        ):
            return IrreversibleGateResult(
                allowed=True,
                reason_codes=[],
                approval_id=approval.approval_id,
            )
    return IrreversibleGateResult(
        allowed=False,
        reason_codes=[
            "TRANSACTION_IRREVERSIBLE_BOUNDARY_REACHED",
            "TRANSACTION_APPROVAL_MISSING",
        ],
    )

