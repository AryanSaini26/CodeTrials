"""Signed source-free reconciliation record."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider, SigningProvider
from codetrials.transactions.reconciliation.outcomes import ReconciliationDecision
from codetrials.transactions.reconciliation.repair import RepairAction


class ReconciliationRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "4.9"
    artifact_type: str = "transaction_reconciliation_record"
    transaction_id: str
    plan_hash: str
    step_id: str
    outcome: str
    decision_hash: str
    repair_plan_hash: str
    operator_resolution_hash: str = ""
    recorded_at: str
    signer: dict[str, object]
    signature: str

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signer", "signature"})


def build_reconciliation_record(
    *,
    plan_hash: str,
    decision: ReconciliationDecision,
    repair_plan: list[RepairAction],
    recorded_at: str,
    operator_resolution_hash: str = "",
    provider: SigningProvider | None = None,
) -> ReconciliationRecord:
    signer = provider or FixtureProvider()
    unsigned = ReconciliationRecord(
        transaction_id=decision.transaction_id,
        plan_hash=plan_hash,
        step_id=decision.step_id,
        outcome=decision.outcome,
        decision_hash=hash_obj(decision.model_dump(mode="json")),
        repair_plan_hash=hash_obj([item.model_dump(mode="json") for item in repair_plan]),
        operator_resolution_hash=operator_resolution_hash,
        recorded_at=recorded_at,
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def verify_reconciliation_record(
    record: ReconciliationRecord, provider: SigningProvider
) -> bool:
    return provider.verify(record.signed_payload(), record.signature)

