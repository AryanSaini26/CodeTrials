"""W3C PROV-compatible and OpenLineage-shaped source-free projections."""

from __future__ import annotations

from typing import cast

from codetrials.memory_integrity.provenance.events import MemoryEvent
from codetrials.memory_integrity.provenance.graph import (
    ProvenanceEdge,
    ProvenanceGraph,
    ProvenanceNode,
    ProvenanceRelationship,
)


def export_w3c_prov(graph: ProvenanceGraph) -> dict[str, object]:
    entities = {
        node.node_id: {"prov:type": node.category, "codetrials:evidenceHash": node.evidence_hash}
        for node in graph.nodes
    }
    relations = [
        {
            "prov:generatedEntity": edge.source_id,
            "prov:usedEntity": edge.target_id,
            "codetrials:relationship": edge.relationship.value,
            "codetrials:derivationHash": edge.derivation_hash,
        }
        for edge in graph.edges
    ]
    return {
        "prefix": {"prov": "http://www.w3.org/ns/prov#", "codetrials": "urn:codetrials:"},
        "entity": entities,
        "wasDerivedFrom": relations,
        "codetrials:graphHash": graph.graph_hash,
    }


def import_w3c_prov(payload: dict[str, object]) -> ProvenanceGraph:
    raw_entities = cast("dict[str, dict[str, object]]", payload.get("entity", {}))
    raw_relations = cast("list[dict[str, object]]", payload.get("wasDerivedFrom", []))
    nodes = tuple(
        ProvenanceNode(
            node_id=node_id,
            category=str(value.get("prov:type", "unknown")),
            evidence_hash=str(value.get("codetrials:evidenceHash", "")),
        )
        for node_id, value in sorted(raw_entities.items())
    )
    edges = tuple(
        ProvenanceEdge(
            source_id=str(value.get("prov:generatedEntity", "")),
            target_id=str(value.get("prov:usedEntity", "")),
            relationship=ProvenanceRelationship(str(value.get("codetrials:relationship", ""))),
            derivation_hash=str(value.get("codetrials:derivationHash", "")),
        )
        for value in raw_relations
    )
    return ProvenanceGraph(
        nodes=nodes,
        edges=edges,
        graph_hash=str(payload.get("codetrials:graphHash", "")),
    )


def to_openlineage_event(event: MemoryEvent) -> dict[str, object]:
    return {
        "eventType": "COMPLETE",
        "eventTime": event.occurred_at,
        "run": {"runId": event.event_id, "facets": {"memoryEventHash": event.event_hash}},
        "job": {
            "namespace": "codetrials-memory",
            "name": event.event_type.value,
            "facets": {"actorOriginId": event.actor_origin_id},
        },
        "inputs": [{"namespace": "memory", "name": event.memory_id}],
        "outputs": [
            {"namespace": "hash", "name": value} for value in event.related_hashes
        ],
        "producer": "https://codetrials.local/memory-integrity",
        "schemaURL": "https://openlineage.io/spec/2-0-2/OpenLineage.json",
    }
