"""Frozen and signed Transaction Plan artifacts."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider, SigningProvider
from codetrials.transactions.models import utc_now
from codetrials.transactions.plans.graph import validate_plan
from codetrials.transactions.plans.schema import TransactionPlan


class FrozenTransactionPlan(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "4.9"
    artifact_type: str = "frozen_transaction_plan"
    plan: TransactionPlan
    plan_hash: str
    frozen_at: str
    signer: dict[str, object]
    signature: str
    invalidated_approval_hashes: list[str] = Field(default_factory=list)

    def signed_payload(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "artifact_type": self.artifact_type,
            "plan_hash": self.plan_hash,
            "frozen_at": self.frozen_at,
        }


def freeze_plan(
    plan: TransactionPlan,
    provider: SigningProvider | None = None,
    *,
    frozen_at: str | None = None,
) -> FrozenTransactionPlan:
    validation = validate_plan(plan)
    if not validation.valid:
        raise ValueError("cannot freeze an invalid Transaction Plan")
    signer = provider or FixtureProvider()
    frozen_plan = plan.model_copy(update={"status": "frozen"})
    plan_hash = hash_obj(frozen_plan.model_dump(mode="json"))
    unsigned = FrozenTransactionPlan(
        plan=frozen_plan,
        plan_hash=plan_hash,
        frozen_at=frozen_at or utc_now(),
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def verify_frozen_plan(
    artifact: FrozenTransactionPlan, provider: SigningProvider
) -> bool:
    return (
        artifact.plan.status == "frozen"
        and artifact.plan_hash == hash_obj(artifact.plan.model_dump(mode="json"))
        and provider.verify(artifact.signed_payload(), artifact.signature)
    )
