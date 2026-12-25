"""Signed, offline-verifiable Memory Provenance Bundle."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.signing import FixtureProvider, SigningProvider
from codetrials.memory_integrity.objects.schema import MemoryObject, verify_memory_object
from codetrials.memory_integrity.origins.models import OriginRecord, verify_origin_record
from codetrials.memory_integrity.provenance.events import MemoryEventLedger, verify_event_ledger
from codetrials.memory_integrity.provenance.graph import (
    ProvenanceCompleteness,
    ProvenanceGraph,
    provenance_completeness,
    verify_provenance_graph,
)
from codetrials.memory_integrity.signing import offline_provider


class MemoryProvenanceBundle(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "memory-provenance-bundle.v1"
    artifact_type: str = "memory_provenance_bundle"
    memories: tuple[MemoryObject, ...]
    origins: tuple[OriginRecord, ...]
    event_ledger: MemoryEventLedger
    graph: ProvenanceGraph
    completeness: ProvenanceCompleteness
    signer: dict[str, object]
    signature: str

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signer", "signature"})


def build_provenance_bundle(
    *,
    memories: tuple[MemoryObject, ...],
    origins: tuple[OriginRecord, ...],
    event_ledger: MemoryEventLedger,
    graph: ProvenanceGraph,
    provider: SigningProvider | None = None,
) -> MemoryProvenanceBundle:
    signer = provider or FixtureProvider()
    unsigned = MemoryProvenanceBundle(
        memories=memories,
        origins=origins,
        event_ledger=event_ledger,
        graph=graph,
        completeness=provenance_completeness(graph),
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def verify_provenance_bundle(
    bundle: MemoryProvenanceBundle,
    provider: SigningProvider | None = None,
) -> bool:
    verifier = provider or offline_provider(bundle.signer)
    return bool(
        verifier
        and verifier.verify(bundle.signed_payload(), bundle.signature)
        and all(verify_memory_object(memory) for memory in bundle.memories)
        and all(verify_origin_record(origin) for origin in bundle.origins)
        and verify_event_ledger(bundle.event_ledger)
        and verify_provenance_graph(bundle.graph)
        and bundle.completeness == provenance_completeness(bundle.graph)
    )
