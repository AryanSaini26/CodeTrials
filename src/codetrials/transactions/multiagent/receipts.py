"""Combined signed transaction receipt chain."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider, SigningProvider
from codetrials.transactions.multiagent.subtransactions import SubTransactionResult


class CombinedTransactionReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "4.9"
    artifact_type: str = "combined_transaction_receipt"
    transaction_id: str
    plan_hash: str
    ordered_child_receipt_hashes: list[str]
    chain_head: str
    outcome: str
    signed_at: str
    signer: dict[str, object]
    signature: str

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signer", "signature"})


def build_combined_receipt(
    *,
    transaction_id: str,
    plan_hash: str,
    results: list[SubTransactionResult],
    signed_at: str,
    provider: SigningProvider | None = None,
) -> CombinedTransactionReceipt:
    signer = provider or FixtureProvider()
    ordered = sorted(results, key=lambda item: item.sub_transaction_id)
    hashes = [item.receipt_hash for item in ordered]
    chain = ""
    for receipt_hash in hashes:
        chain = hash_obj({"previous": chain, "receipt_hash": receipt_hash})
    outcome = (
        "passed"
        if results and all(item.status == "passed" for item in results)
        else "incomplete"
    )
    unsigned = CombinedTransactionReceipt(
        transaction_id=transaction_id,
        plan_hash=plan_hash,
        ordered_child_receipt_hashes=hashes,
        chain_head=chain,
        outcome=outcome,
        signed_at=signed_at,
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def verify_combined_receipt(
    receipt: CombinedTransactionReceipt, provider: SigningProvider
) -> bool:
    chain = ""
    for receipt_hash in receipt.ordered_child_receipt_hashes:
        chain = hash_obj({"previous": chain, "receipt_hash": receipt_hash})
    return chain == receipt.chain_head and provider.verify(
        receipt.signed_payload(), receipt.signature
    )
