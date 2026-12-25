"""Deterministic Idempotency Fingerprints bound to the complete approved operation."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj


class IdempotencyFingerprint(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "1"
    transaction_id: str
    step_id: str
    participant_id: str
    operation_category: str
    resource_hash: str
    arguments_hash: str
    plan_version: int
    fingerprint: str

    def operation_key(self) -> str:
        return hash_obj(self.model_dump(
            mode="json", exclude={"arguments_hash", "fingerprint"}
        ))


def build_fingerprint(
    *,
    transaction_id: str,
    step_id: str,
    participant_id: str,
    operation_category: str,
    resource_hash: str,
    arguments_hash: str,
    plan_version: int,
) -> IdempotencyFingerprint:
    values = {
        "transaction_id": transaction_id,
        "step_id": step_id,
        "participant_id": participant_id,
        "operation_category": operation_category,
        "resource_hash": resource_hash,
        "arguments_hash": arguments_hash,
        "plan_version": plan_version,
    }
    return IdempotencyFingerprint(
        transaction_id=transaction_id,
        step_id=step_id,
        participant_id=participant_id,
        operation_category=operation_category,
        resource_hash=resource_hash,
        arguments_hash=arguments_hash,
        plan_version=plan_version,
        fingerprint=hash_obj(values),
    )
