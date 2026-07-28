"""Step, prepare, commit, and Transaction Outcome Receipt v1."""

from __future__ import annotations

from typing import Literal, cast

from pydantic import BaseModel, ConfigDict, Field

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider, SigningProvider

ReceiptType = Literal[
    "step_execution_receipt",
    "prepare_receipt",
    "commit_receipt",
    "transaction_outcome_receipt",
]


class SignedTransactionReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "1"
    receipt_type: ReceiptType
    receipt_id: str
    transaction_id: str
    plan_hash: str
    step_id: str = ""
    participant_id: str = ""
    outcome_category: str
    binding_hashes: dict[str, str]
    reason_codes: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    previous_receipt_hash: str = ""
    signed_at: str
    signer: dict[str, object]
    signature: str

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signer", "signature"})

    def receipt_hash(self) -> str:
        return hash_obj(self.model_dump(mode="json"))


def _build(
    *,
    receipt_type: ReceiptType,
    transaction_id: str,
    plan_hash: str,
    step_id: str,
    participant_id: str,
    outcome_category: str,
    binding_hashes: dict[str, str],
    signed_at: str,
    reason_codes: list[str] | None = None,
    limitations: list[str] | None = None,
    previous_receipt_hash: str = "",
    provider: SigningProvider | None = None,
) -> SignedTransactionReceipt:
    signer = provider or FixtureProvider()
    identity = {
        "receipt_type": receipt_type,
        "transaction_id": transaction_id,
        "plan_hash": plan_hash,
        "step_id": step_id,
        "participant_id": participant_id,
        "binding_hashes": dict(sorted(binding_hashes.items())),
    }
    unsigned = SignedTransactionReceipt(
        receipt_type=receipt_type,
        receipt_id="transaction-receipt-" + hash_obj(identity)[:24],
        transaction_id=transaction_id,
        plan_hash=plan_hash,
        step_id=step_id,
        participant_id=participant_id,
        outcome_category=outcome_category,
        binding_hashes=dict(sorted(binding_hashes.items())),
        reason_codes=reason_codes or [],
        limitations=limitations or [],
        previous_receipt_hash=previous_receipt_hash,
        signed_at=signed_at,
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def build_step_receipt(**kwargs: object) -> SignedTransactionReceipt:
    return _build(receipt_type="step_execution_receipt", **kwargs)  # type: ignore[arg-type]


def build_prepare_receipt(**kwargs: object) -> SignedTransactionReceipt:
    return _build(receipt_type="prepare_receipt", **kwargs)  # type: ignore[arg-type]


def build_commit_receipt(**kwargs: object) -> SignedTransactionReceipt:
    return _build(receipt_type="commit_receipt", **kwargs)  # type: ignore[arg-type]


_OUTCOME_BINDINGS = {
    "intent",
    "frozen_plan",
    "participants",
    "preconditions",
    "reservations",
    "approvals",
    "permits",
    "step_outcomes",
    "reconciliation",
    "compensation",
    "invariants",
    "final_state",
    "signatures",
}


def build_outcome_receipt(**kwargs: object) -> SignedTransactionReceipt:
    binding_hashes = kwargs.get("binding_hashes")
    if not isinstance(binding_hashes, dict):
        raise ValueError("outcome receipt requires binding hashes")
    typed_bindings = cast("dict[object, object]", binding_hashes)
    missing = _OUTCOME_BINDINGS - {str(key) for key in typed_bindings}
    if missing:
        raise ValueError("outcome receipt missing bindings: " + ", ".join(sorted(missing)))
    return _build(receipt_type="transaction_outcome_receipt", **kwargs)  # type: ignore[arg-type]


def verify_transaction_receipt(
    receipt: SignedTransactionReceipt, provider: SigningProvider
) -> bool:
    return provider.verify(receipt.signed_payload(), receipt.signature)
