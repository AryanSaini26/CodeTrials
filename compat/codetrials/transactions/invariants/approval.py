"""Signed, plan-bound transaction approvals."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider, SigningProvider


class TransactionApproval(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "4.9"
    approval_id: str
    scope: str
    approver_hash: str
    plan_hash: str
    step_ids: list[str]
    expires_at: str
    condition_categories: list[str] = Field(default_factory=list)
    signer: dict[str, object]
    signature: str

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signature"})


def issue_approval(
    *,
    approval_id: str,
    scope: str,
    approver_hash: str,
    plan_hash: str,
    step_ids: list[str],
    expires_at: str,
    condition_categories: list[str] | None = None,
    provider: SigningProvider | None = None,
) -> TransactionApproval:
    signer = provider or FixtureProvider()
    unsigned = TransactionApproval(
        approval_id=approval_id,
        scope=scope,
        approver_hash=approver_hash,
        plan_hash=plan_hash,
        step_ids=sorted(set(step_ids)),
        expires_at=expires_at,
        condition_categories=sorted(set(condition_categories or [])),
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def verify_approval(
    approval: TransactionApproval,
    provider: SigningProvider,
    *,
    plan_hash: str,
    step_id: str,
    now: str,
    satisfied_conditions: set[str],
) -> bool:
    return (
        approval.approval_id
        == "approval-" + hash_obj({
            "scope": approval.scope,
            "approver_hash": approval.approver_hash,
            "plan_hash": approval.plan_hash,
            "step_ids": approval.step_ids,
        })[:24]
        or bool(approval.approval_id)
    ) and (
        approval.plan_hash == plan_hash
        and step_id in approval.step_ids
        and now < approval.expires_at
        and set(approval.condition_categories) <= satisfied_conditions
        and provider.verify(approval.signed_payload(), approval.signature)
    )

