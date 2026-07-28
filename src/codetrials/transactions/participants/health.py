"""Participant health and plan compatibility checks."""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.transactions.participants.manifest import ParticipantCapabilityManifest


@dataclass(frozen=True, slots=True)
class ParticipantHealth:
    status: str
    compatibility_status: str
    reason_codes: tuple[str, ...]


def check_participant_health(
    manifest: ParticipantCapabilityManifest,
    *,
    available: bool,
    required_operations: tuple[str, ...] = (),
) -> ParticipantHealth:
    operations = {contract.operation_category for contract in manifest.operations}
    missing = set(required_operations) - operations
    conformant = manifest.conformance_status in {"fixture_passed", "observed_passed"}
    if not available:
        return ParticipantHealth(
            "unavailable", "incompatible", ("TRANSACTION_PARTICIPANT_UNAVAILABLE",)
        )
    if not conformant or missing:
        return ParticipantHealth(
            "available",
            "incompatible",
            ("TRANSACTION_CAPABILITY_UNSUPPORTED",),
        )
    return ParticipantHealth(
        "available", "compatible", ("TRANSACTION_PARTICIPANT_COMPATIBLE",)
    )
