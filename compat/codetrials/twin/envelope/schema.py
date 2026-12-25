"""Verified Operational Envelope v1 schema."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class VerificationBackendBinding(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    backend: str
    result_hash: str
    verification_status: str
    completeness: str
    bound: int | None = Field(default=None, ge=1)
    limitations: tuple[str, ...] = ()


class OperationalEnvelope(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1"] = "1"
    artifact_type: Literal["verified_operational_envelope"] = (
        "verified_operational_envelope"
    )
    envelope_id: str
    envelope_hash: str
    model_hash: str
    snapshot_category: str
    snapshot_hash: str
    property_hashes: tuple[str, ...]
    assumptions: tuple[str, ...]
    bounds: dict[str, int]
    transaction_plan_hash: str
    participant_contract_hashes: tuple[str, ...]
    authority_hash: str
    policy_hash: str
    verification_backends: tuple[VerificationBackendBinding, ...]
    required_runtime_guards: tuple[str, ...]
    required_approvals: tuple[str, ...]
    attested_runtime_identity_hash: str = ""
    issued_at: str
    expires_at: str
    limitations: tuple[str, ...]
    signer: dict[str, object]
    signature: str

    def binding_payload(self) -> dict[str, object]:
        return self.model_dump(
            mode="json",
            exclude={"envelope_id", "envelope_hash", "signer", "signature"},
        )

    def signed_payload(self) -> dict[str, object]:
        return {
            "artifact_type": self.artifact_type,
            "schema_version": self.schema_version,
            "envelope_id": self.envelope_id,
            "envelope_hash": self.envelope_hash,
            "binding": self.binding_payload(),
        }
