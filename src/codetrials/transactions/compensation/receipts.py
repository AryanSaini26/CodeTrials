"""Signed Compensation Receipts using the existing signing provider."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider, SigningProvider
from codetrials.transactions.compensation.executor import CompensationExecution


class CompensationReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "4.9"
    artifact_type: str = "compensation_receipt"
    transaction_id: str
    plan_hash: str
    original_step_id: str
    contract_hash: str
    execution_hash: str
    outcome: str
    signed_at: str
    signer: dict[str, object]
    signature: str

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signer", "signature"})


def build_compensation_receipt(
    *,
    transaction_id: str,
    plan_hash: str,
    contract: object,
    execution: CompensationExecution,
    signed_at: str,
    provider: SigningProvider | None = None,
) -> CompensationReceipt:
    signer = provider or FixtureProvider()
    unsigned = CompensationReceipt(
        transaction_id=transaction_id,
        plan_hash=plan_hash,
        original_step_id=execution.original_step_id,
        contract_hash=hash_obj(contract),
        execution_hash=hash_obj(execution.model_dump(mode="json")),
        outcome=execution.status,
        signed_at=signed_at,
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def verify_compensation_receipt(
    receipt: CompensationReceipt, provider: SigningProvider
) -> bool:
    return provider.verify(receipt.signed_payload(), receipt.signature)
