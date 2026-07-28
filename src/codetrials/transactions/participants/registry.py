"""Fail-closed in-process participant registry."""

from __future__ import annotations

from codetrials.transactions.participants.manifest import ParticipantCapabilityManifest


class ParticipantRegistry:
    def __init__(self) -> None:
        self._manifests: dict[str, ParticipantCapabilityManifest] = {}

    def register(
        self,
        manifest: ParticipantCapabilityManifest,
        *,
        replace: bool = False,
    ) -> None:
        if manifest.participant_id in self._manifests and not replace:
            raise ValueError(f"participant already registered: {manifest.participant_id}")
        self._manifests[manifest.participant_id] = manifest

    def get(
        self,
        participant_id: str,
        *,
        require_conformant: bool = True,
    ) -> ParticipantCapabilityManifest:
        manifest = self._manifests.get(participant_id)
        if manifest is None:
            raise ValueError(f"unknown participant: {participant_id}")
        if require_conformant and manifest.conformance_status not in {
            "fixture_passed",
            "observed_passed",
        }:
            raise ValueError(f"participant is not conformant: {participant_id}")
        return manifest

    def manifests(self) -> tuple[ParticipantCapabilityManifest, ...]:
        return tuple(self._manifests[key] for key in sorted(self._manifests))

    def compatible(
        self,
        participant_id: str,
        *,
        operation_category: str,
        requested_guarantee: str,
    ) -> bool:
        from codetrials.transactions.effects.guarantees import classify_guarantee

        manifest = self.get(participant_id)
        for contract in manifest.operations:
            if contract.operation_category != operation_category:
                continue
            guarantee = classify_guarantee(
                contract, conformance_status=manifest.conformance_status
            )
            return guarantee == requested_guarantee or requested_guarantee == "best_effort"
        return False
