"""Participant discovery seams; declarations remain untrusted until conformance."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from codetrials.transactions.participants.manifest import ParticipantCapabilityManifest


@runtime_checkable
class ParticipantDiscoveryAdapter(Protocol):
    def discover(self) -> list[ParticipantCapabilityManifest]: ...


class DeclaredDiscoveryAdapter:
    def __init__(self, manifests: list[ParticipantCapabilityManifest]) -> None:
        self._manifests = manifests

    def discover(self) -> list[ParticipantCapabilityManifest]:
        return [
            manifest.model_copy(update={"conformance_status": "declared_untrusted"})
            for manifest in self._manifests
        ]


class FixtureDiscoveryAdapter:
    def __init__(self, manifests: list[ParticipantCapabilityManifest]) -> None:
        self._manifests = manifests

    def discover(self) -> list[ParticipantCapabilityManifest]:
        return [
            manifest.model_copy(update={
                "conformance_status": "fixture_passed",
                "evidence_origin": "fixture",
            })
            for manifest in self._manifests
        ]
