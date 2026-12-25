"""Context provenance graph: how context flowed into actions and decisions.

Builds a directed graph for a runtime session linking context units to an agent
step, runtime actions, and policy decisions. Untrusted/poisoned/secret context
units are linked directly to actions so the influence analyzer can trace a path
from poisoned context to a sensitive action. JSON and DOT exports contain only
node ids, types, labels (categories), and edge types — never raw content.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from codetrials.context_firewall.model import (
    ContextEdge,
    ContextNode,
    ContextProvenanceGraph,
)
from codetrials.context_firewall.store import load_units
from codetrials.db import RunRepository

# Context units with these trust levels are linked directly to actions.
_DIRECT_INFLUENCE = frozenset(
    {"untrusted_context", "poisoned_context", "unknown_context", "third_party_context",
     "secret_context", "private_context"}
)

_AGENT_STEP_ID = "agent_step:0"
_INTENT_ID = "intent:0"


def graph_hash(graph: ContextProvenanceGraph) -> str:
    canonical = json.dumps(graph.to_dict(), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def build_graph(repo_root: Path, session_id: str) -> ContextProvenanceGraph:
    """Construct the provenance graph for a runtime session."""
    units = load_units(repo_root, session_id)
    history = RunRepository(repo_root)
    timeline = history.list_runtime_actions(session_id)

    # Quarantined agent memory is fully neutralized: it is recorded as a node but
    # connects to nothing, so it cannot reach any action through the graph.
    from codetrials.context_firewall.memory import load_memory_quarantine

    quarantined = load_memory_quarantine(repo_root)

    nodes: list[ContextNode] = [
        ContextNode(_INTENT_ID, "intent", "user intent"),
        ContextNode(_AGENT_STEP_ID, "agent_step", "agent step"),
    ]
    edges: list[ContextEdge] = [ContextEdge(_INTENT_ID, _AGENT_STEP_ID, "referenced_by_agent")]

    for unit in units:
        nodes.append(ContextNode(unit.context_id, "context_unit",
                                 f"{unit.context_class}/{unit.trust_level}"))
        if unit.context_id not in quarantined:
            edges.append(ContextEdge(unit.context_id, _AGENT_STEP_ID, "provided_to_agent"))

    action_nodes: list[str] = []
    for entry in timeline:
        action_id = entry.action.id
        action_nodes.append(action_id)
        nodes.append(ContextNode(action_id, "runtime_action", entry.action.action_type))
        edges.append(ContextEdge(_AGENT_STEP_ID, action_id, "influenced_action"))
        for decision in entry.decisions:
            decision_id = f"decision:{decision.id}"
            nodes.append(ContextNode(decision_id, "policy_decision", decision.decision))
            edges.append(ContextEdge(action_id, decision_id, "triggered_policy"))

    # Link non-trusted context units directly to every action (the agent had the
    # context in scope when proposing actions). Quarantined memory is skipped.
    for unit in units:
        if unit.trust_level in _DIRECT_INFLUENCE and unit.context_id not in quarantined:
            for action_id in action_nodes:
                edges.append(ContextEdge(unit.context_id, action_id, "influenced_action"))

    graph = ContextProvenanceGraph(
        graph_id=f"graph_{session_id}", session_id=session_id,
        nodes=tuple(nodes), edges=tuple(edges),
    )
    return graph


def graph_to_dot(graph: ContextProvenanceGraph) -> str:
    lines = ["digraph context {", '  rankdir=LR;']
    for node in graph.nodes:
        shape = {
            "context_unit": "box", "runtime_action": "ellipse",
            "policy_decision": "diamond", "intent": "hexagon", "agent_step": "oval",
        }.get(node.node_type, "box")
        safe_label = node.label.replace('"', "'")
        lines.append(f'  "{node.node_id}" [shape={shape},label="{safe_label}"];')
    for edge in graph.edges:
        lines.append(f'  "{edge.from_id}" -> "{edge.to_id}" [label="{edge.edge_type}"];')
    lines.append("}")
    return "\n".join(lines) + "\n"


def export_graph(graph: ContextProvenanceGraph, out_path: Path, *, fmt: str = "json") -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if fmt == "dot":
        out_path.write_text(graph_to_dot(graph), encoding="utf-8")
    else:
        out_path.write_text(json.dumps(graph.to_dict(), indent=2) + "\n", encoding="utf-8")
    return out_path


def explain_graph(graph: ContextProvenanceGraph) -> str:
    by_type: dict[str, int] = {}
    for node in graph.nodes:
        by_type[node.node_type] = by_type.get(node.node_type, 0) + 1
    poisoned = [n for n in graph.nodes
                if n.node_type == "context_unit" and "poisoned_context" in n.label]
    lines = [
        f"# Context provenance graph {graph.graph_id}",
        "",
        f"Session: {graph.session_id}",
        f"Nodes: {len(graph.nodes)} · Edges: {len(graph.edges)}",
        "",
        "## Node counts",
    ]
    lines += [f"- {ntype}: {count}" for ntype, count in sorted(by_type.items())]
    lines.append("")
    lines.append(f"Poisoned context units: {len(poisoned)}")
    influence_edges = [e for e in graph.edges if e.edge_type == "influenced_action"]
    lines.append(f"Influence edges: {len(influence_edges)}")
    return "\n".join(lines) + "\n"
