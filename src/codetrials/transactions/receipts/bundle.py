"""Receipt-bundle export with truncation and substitution detection."""

from __future__ import annotations

from collections.abc import Mapping

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider, SigningProvider
from codetrials.transactions.receipts.models import (
    SignedTransactionReceipt,
    verify_transaction_receipt,
)


class TransactionReceiptBundle(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "4.9"
    artifact_type: str = "transaction_receipt_bundle"
    transaction_id: str
    plan_hash: str
    receipts: list[SignedTransactionReceipt]
    expected_receipt_count: int
    ordered_receipt_hashes: list[str]
    chain_head: str
    exported_at: str
    signer: dict[str, object]
    signature: str

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(
            mode="json",
            exclude={"receipts", "signer", "signature"},
        )


def _chain(hashes: list[str]) -> str:
    head = ""
    for item in hashes:
        head = hash_obj({"previous": head, "receipt_hash": item})
    return head


def build_receipt_bundle(
    *,
    transaction_id: str,
    plan_hash: str,
    receipts: list[SignedTransactionReceipt],
    exported_at: str,
    provider: SigningProvider | None = None,
) -> TransactionReceiptBundle:
    signer = provider or FixtureProvider()
    hashes = [receipt.receipt_hash() for receipt in receipts]
    unsigned = TransactionReceiptBundle(
        transaction_id=transaction_id,
        plan_hash=plan_hash,
        receipts=receipts,
        expected_receipt_count=len(receipts),
        ordered_receipt_hashes=hashes,
        chain_head=_chain(hashes),
        exported_at=exported_at,
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def verify_receipt_bundle(
    bundle: TransactionReceiptBundle,
    provider: SigningProvider,
    receipt_providers: Mapping[str, SigningProvider],
) -> bool:
    hashes = [receipt.receipt_hash() for receipt in bundle.receipts]
    if (
        len(bundle.receipts) != bundle.expected_receipt_count
        or hashes != bundle.ordered_receipt_hashes
        or _chain(hashes) != bundle.chain_head
        or not provider.verify(bundle.signed_payload(), bundle.signature)
    ):
        return False
    for receipt in bundle.receipts:
        key_id = str(receipt.signer.get("key_id", ""))
        signer = receipt_providers.get(key_id)
        if (
            signer is None
            or receipt.transaction_id != bundle.transaction_id
            or receipt.plan_hash != bundle.plan_hash
            or not verify_transaction_receipt(receipt, signer)
        ):
            return False
    return True
