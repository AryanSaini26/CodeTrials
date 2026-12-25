"""Source-free Memory Provenance Graph and completeness appraisal."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, model_validator

from codetrials.exchange.common import hash_obj
from codetrials.memory_integrity.objects.schema import MemoryObject
from codetrials.memory_integrity.origins.models import OriginRecord


class ProvenanceRelationship(StrEnum):
    OBSERVED_FROM = "observed_from"
    DERIVED_FROM = "derived_from"
    SUMMARIZED_FROM = "summarized_from"
    COPIED_FROM = "copied_from"
    ECHOED_FROM = "echoed_from"
    CONTRADICTED_BY = "contradicted_by"
    SUPERSEDED_BY = "superseded_by"
    CORROBORATED_BY = "corroborated_by"
    INFLUENCED = "influenced"
    REPAIRED_BY = "repaired_by"
    DELETED_BY = "deleted_by"


class ProvenanceNode(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    node_id: str
    category: str
    evidence_hash: str


class ProvenanceEdge(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    source_id: str
    target_id: str
    relationship: ProvenanceRelationship
    derivation_hash: str


class ProvenanceGraph(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "memory-provenance-graph.v1"
    artifact_type: str = "memory_provenance_graph"
    nodes: tuple[ProvenanceNode, ...]
    edges: tuple[ProvenanceEdge, ...]
    graph_hash: str

    @model_validator(mode="after")
    def valid_references(self) -> ProvenanceGraph:
        ids = {node.node_id for node in self.nodes}
        if len(ids) != len(self.nodes):
            raise ValueError("provenance node ids must be unique")
        if any(edge.source_id not in ids or edge.target_id not in ids for edge in self.edges):
            raise ValueError("provenance edge references an unknown node")
        return self

    def hash_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"graph_hash"})


class ProvenanceCompleteness(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: str
    memory_count: int
    origin_count: int
    missing_reference_count: int
    missing_references: tuple[str, ...]
    reason_codes: tuple[str, ...]


def _edge(source: str, target: str, relationship: ProvenanceRelationship) -> ProvenanceEdge:
    return ProvenanceEdge(
        source_id=source,
        target_id=target,
        relationship=relationship,
        derivation_hash=hash_obj(
            {"source_id": source, "target_id": target, "relationship": relationship.value}
        ),
    )


def build_provenance_graph(
    memories: tuple[MemoryObject, ...],
    origins: tuple[OriginRecord, ...] = (),
    edges: tuple[ProvenanceEdge, ...] = (),
) -> ProvenanceGraph:
    nodes: dict[str, ProvenanceNode] = {}
    for origin in origins:
        nodes[origin.origin_id] = ProvenanceNode(
            node_id=origin.origin_id,
            category="origin",
            evidence_hash=origin.identity_evidence_hash,
        )
    generated_edges = list(edges)
    for memory in memories:
        nodes[memory.object_id] = ProvenanceNode(
            node_id=memory.object_id,
            category="memory",
            evidence_hash=memory.content_hash,
        )
        if memory.origin.origin_id not in nodes:
            nodes[memory.origin.origin_id] = ProvenanceNode(
                node_id=memory.origin.origin_id,
                category="origin_binding",
                evidence_hash=memory.origin.identity_evidence_hash,
            )
        generated_edges.append(
            _edge(memory.object_id, memory.origin.origin_id, ProvenanceRelationship.OBSERVED_FROM)
        )
        for reference in memory.derivation_references:
            if reference not in nodes:
                nodes[reference] = ProvenanceNode(
                    node_id=reference,
                    category="missing_reference",
                    evidence_hash=hash_obj({"reference": reference}),
                )
            generated_edges.append(
                _edge(memory.object_id, reference, ProvenanceRelationship.DERIVED_FROM)
            )
        for reference in memory.corroboration_references:
            if reference not in nodes:
                nodes[reference] = ProvenanceNode(
                    node_id=reference,
                    category="missing_reference",
                    evidence_hash=hash_obj({"reference": reference}),
                )
            generated_edges.append(
                _edge(memory.object_id, reference, ProvenanceRelationship.CORROBORATED_BY)
            )
    ordered_nodes = tuple(sorted(nodes.values(), key=lambda item: item.node_id))
    ordered_edges = tuple(
        sorted(
            generated_edges,
            key=lambda item: (item.source_id, item.target_id, item.relationship.value),
        )
    )
    pending = ProvenanceGraph(nodes=ordered_nodes, edges=ordered_edges, graph_hash="pending")
    return pending.model_copy(update={"graph_hash": hash_obj(pending.hash_payload())})


def provenance_completeness(graph: ProvenanceGraph) -> ProvenanceCompleteness:
    missing = tuple(
        sorted(node.node_id for node in graph.nodes if node.category == "missing_reference")
    )
    return ProvenanceCompleteness(
        status="complete" if not missing else "incomplete",
        memory_count=sum(node.category == "memory" for node in graph.nodes),
        origin_count=sum(node.category in {"origin", "origin_binding"} for node in graph.nodes),
        missing_reference_count=len(missing),
        missing_references=missing,
        reason_codes=() if not missing else ("MEMORY_PROVENANCE_INCOMPLETE",),
    )


def verify_provenance_graph(graph: ProvenanceGraph) -> bool:
    return graph.graph_hash == hash_obj(graph.hash_payload())
