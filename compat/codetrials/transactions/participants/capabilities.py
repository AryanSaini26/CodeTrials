"""Participant capability projections used by reports and APIs."""

from __future__ import annotations

from codetrials.transactions.effects.guarantees import classify_guarantee
from codetrials.transactions.participants.manifest import ParticipantCapabilityManifest


def capability_projection(
    manifest: ParticipantCapabilityManifest,
) -> dict[str, object]:
    return {
        "schema_version": "4.9",
        "participant_id": manifest.participant_id,
        "participant_category": manifest.participant_category,
        "conformance_status": manifest.conformance_status,
        "operations": [
            {
                "operation_category": contract.operation_category,
                "effect_class": contract.effect_class,
                "guarantee": classify_guarantee(
                    contract, conformance_status=manifest.conformance_status
                ),
            }
            for contract in sorted(
                manifest.operations, key=lambda item: item.operation_category
            )
        ],
        "limitations": sorted(set(manifest.limitations)),
    }
