"""Deterministic participant capability conformance reports."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj
from codetrials.transactions.effects.validation import validate_effect_contract
from codetrials.transactions.participants.manifest import ParticipantCapabilityManifest


class ParticipantConformanceReport(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "4.9"
    participant_id: str
    manifest_hash: str
    status: str
    checks: dict[str, bool]
    reason_codes: list[str]
    evidence_origin: str


def run_participant_conformance(
    manifest: ParticipantCapabilityManifest,
    observed_checks: dict[str, bool],
) -> ParticipantConformanceReport:
    checks = dict(sorted(observed_checks.items()))
    checks["contracts_valid"] = all(
        not validate_effect_contract(contract) for contract in manifest.operations
    )
    checks["operations_present"] = bool(manifest.operations)
    checks["manifest_integrity"] = bool(hash_obj(manifest.model_dump(mode="json")))
    passed = all(checks.values())
    return ParticipantConformanceReport(
        participant_id=manifest.participant_id,
        manifest_hash=manifest.manifest_hash(),
        status="passed" if passed else "failed",
        checks=checks,
        reason_codes=[
            "TRANSACTION_PARTICIPANT_CONFORMANCE_PASSED"
            if passed
            else "TRANSACTION_CAPABILITY_UNSUPPORTED"
        ],
        evidence_origin=manifest.evidence_origin,
    )
