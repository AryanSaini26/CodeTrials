"""Public-safe causal evidence graph for incident forensics."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.incident.linkage import IncidentReleaseLinkResult
from codetrials.incident.model import IncidentSignal
from codetrials.incident.timeline import IncidentTimeline
from codetrials.risk.secrets import scan_and_redact


class IncidentCausalGraphError(ValueError):
    """Raised when a causal graph cannot be built or loaded."""


@dataclass(frozen=True, slots=True)
class CausalGraphNode:
    node_id: str
    kind: str
    public_safe_label: str

    def to_dict(self) -> dict[str, object]:
        return {
            "node_id": self.node_id,
            "kind": self.kind,
            "public_safe_label": self.public_safe_label,
        }


@dataclass(frozen=True, slots=True)
class CausalGraphEdge:
    source: str
    target: str
    relationship: str
    public_safe_summary: str

    def to_dict(self) -> dict[str, object]:
        return {
            "source": self.source,
            "target": self.target,
            "relationship": self.relationship,
            "public_safe_summary": self.public_safe_summary,
        }


@dataclass(frozen=True, slots=True)
class IncidentCausalGraph:
    graph_id: str
    incident_id: str
    schema_version: str
    nodes: tuple[CausalGraphNode, ...]
    edges: tuple[CausalGraphEdge, ...]
    explanation: str

    def to_dict(self) -> dict[str, object]:
        return {
            "graph_id": self.graph_id,
            "incident_id": self.incident_id,
            "schema_version": self.schema_version,
            "nodes": [node.to_dict() for node in self.nodes],
            "edges": [edge.to_dict() for edge in self.edges],
            "explanation": self.explanation,
        }


def build_causal_graph(
    signal: IncidentSignal,
    *,
    linkage: IncidentReleaseLinkResult | None = None,
    timeline: IncidentTimeline | None = None,
) -> IncidentCausalGraph:
    nodes: list[CausalGraphNode] = [
        _node(f"incident:{signal.incident_id}", "incident", signal.public_safe_summary)
    ]
    edges: list[CausalGraphEdge] = []
    incident_node = nodes[0].node_id
    for service in signal.affected_service_categories:
        service_node = f"service:{service}"
        nodes.append(_node(service_node, "service", f"Service category: {service}"))
        edges.append(_edge(incident_node, service_node, "affected", "Incident affected service."))
    for category in signal.signal_categories:
        signal_node = f"signal:{category}"
        monitor_node = f"monitor:{category}"
        nodes.append(_node(signal_node, "signal", f"Signal category: {category}"))
        nodes.append(_node(monitor_node, "monitor", f"Monitor category: {category}"))
        edges.append(_edge(incident_node, signal_node, "affected", "Incident emitted signal."))
        edges.append(
            _edge(signal_node, monitor_node, "monitored_by", "Signal monitored by category.")
        )
    if linkage is not None and linkage.linked_release_id is not None:
        release_node = f"release_candidate:{linkage.linked_release_id}"
        ai_node = f"ai_change:{linkage.linked_release_id}"
        nodes.append(_node(release_node, "release_candidate", linkage.linked_release_id))
        nodes.append(_node(ai_node, "ai_change", "AI-generated change evidence"))
        edges.append(
            _edge(
                release_node,
                incident_node,
                "occurred_after",
                "Incident followed linked release.",
            )
        )
        edges.append(_edge(ai_node, release_node, "touched_by_change", "AI change in release."))
        for service in signal.affected_service_categories:
            edges.append(
                _edge(ai_node, f"service:{service}", "touched_by_change", "Change touched service.")
            )
    if timeline is not None:
        timeline_node = f"timeline:{timeline.incident_id}"
        nodes.append(_node(timeline_node, "release_attestation", "Timeline evidence"))
        edges.append(
            _edge(timeline_node, incident_node, "validated_by", "Timeline validates order.")
        )
    deduped_nodes = tuple({node.node_id: node for node in nodes}.values())
    deduped_edges = tuple(dict.fromkeys(edges))
    graph_id = f"ctgraph_{_sha(signal.incident_id)[:16]}"
    return IncidentCausalGraph(
        graph_id=graph_id,
        incident_id=signal.incident_id,
        schema_version="1.0",
        nodes=deduped_nodes,
        edges=deduped_edges,
        explanation=explain_causal_graph(signal.incident_id, deduped_nodes, deduped_edges),
    )


def causal_graph_to_json(graph: IncidentCausalGraph) -> str:
    return json.dumps(graph.to_dict(), indent=2, sort_keys=True) + "\n"


def load_causal_graph_file(path: Path) -> IncidentCausalGraph:
    try:
        data: object = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise IncidentCausalGraphError(f"causal graph not found: {path}") from error
    if not isinstance(data, dict):
        raise IncidentCausalGraphError(f"{path} must contain a JSON object")
    payload = cast(Mapping[str, object], data)
    return IncidentCausalGraph(
        graph_id=str(payload.get("graph_id", "")),
        incident_id=str(payload.get("incident_id", "")),
        schema_version=str(payload.get("schema_version", "1.0")),
        nodes=tuple(_load_nodes(payload.get("nodes", []))),
        edges=tuple(_load_edges(payload.get("edges", []))),
        explanation=str(payload.get("explanation", "")),
    )


def causal_graph_to_dot(graph: IncidentCausalGraph) -> str:
    lines = ["digraph codetrials_incident {", "  rankdir=LR;"]
    for node in graph.nodes:
        lines.append(f'  "{_dot(node.node_id)}" [label="{_dot(node.public_safe_label)}"];')
    for edge in graph.edges:
        lines.append(
            f'  "{_dot(edge.source)}" -> "{_dot(edge.target)}" '
            f'[label="{_dot(edge.relationship)}"];'
        )
    lines.append("}")
    return "\n".join(lines) + "\n"


def explain_causal_graph(
    incident_id: str,
    nodes: tuple[CausalGraphNode, ...],
    edges: tuple[CausalGraphEdge, ...],
) -> str:
    kinds = ", ".join(sorted({node.kind for node in nodes})) or "none"
    return (
        "# Incident causal evidence graph\n\n"
        f"Incident: {incident_id}\n"
        f"Nodes: {len(nodes)}\n"
        f"Edges: {len(edges)}\n"
        f"Node kinds: {kinds}\n"
    )


def _node(node_id: str, kind: str, label: str) -> CausalGraphNode:
    return CausalGraphNode(
        node_id=node_id,
        kind=kind,
        public_safe_label=scan_and_redact(label, f"incident.graph.{kind}").text,
    )


def _edge(source: str, target: str, relationship: str, summary: str) -> CausalGraphEdge:
    return CausalGraphEdge(
        source=source,
        target=target,
        relationship=relationship,
        public_safe_summary=scan_and_redact(summary, "incident.graph.edge").text,
    )


def _load_nodes(value: object) -> list[CausalGraphNode]:
    nodes: list[CausalGraphNode] = []
    if isinstance(value, list):
        for item in cast(list[object], value):
            if isinstance(item, dict):
                record = cast(Mapping[str, object], item)
                nodes.append(
                    CausalGraphNode(
                        node_id=str(record.get("node_id", "")),
                        kind=str(record.get("kind", "")),
                        public_safe_label=str(record.get("public_safe_label", "")),
                    )
                )
    return nodes


def _load_edges(value: object) -> list[CausalGraphEdge]:
    edges: list[CausalGraphEdge] = []
    if isinstance(value, list):
        for item in cast(list[object], value):
            if isinstance(item, dict):
                record = cast(Mapping[str, object], item)
                edges.append(
                    CausalGraphEdge(
                        source=str(record.get("source", "")),
                        target=str(record.get("target", "")),
                        relationship=str(record.get("relationship", "")),
                        public_safe_summary=str(record.get("public_safe_summary", "")),
                    )
                )
    return edges


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _dot(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')
