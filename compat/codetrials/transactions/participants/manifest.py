"""Participant Capability Manifest v1."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from codetrials.exchange.common import hash_obj
from codetrials.transactions.effects.schema import SideEffectContract


class ParticipantCapabilityManifest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1"] = "1"
    participant_id: str
    participant_category: str
    manifest_version: int = Field(default=1, ge=1)
    operations: list[SideEffectContract]
    supported_preconditions: list[str] = Field(default_factory=list)
    supports_reservations: bool = False
    supports_leases: bool = False
    supports_fencing: bool = False
    supports_prepare_commit: bool = False
    supports_reconciliation: bool = False
    health_probe_category: str = "fixture"
    conformance_status: Literal[
        "declared_untrusted",
        "fixture_passed",
        "observed_passed",
        "failed",
    ] = "declared_untrusted"
    evidence_origin: Literal["fixture", "sandbox", "emulated", "observed"] = "fixture"
    limitations: list[str] = Field(default_factory=list)

    def manifest_hash(self) -> str:
        return hash_obj(self.model_dump(mode="json"))
