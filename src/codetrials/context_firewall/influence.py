"""Influence analyzer: did untrusted/poisoned context influence a proposed action?

Deterministic, bounded graph traversal. For each runtime action node we find every
non-trusted context unit that reaches it, build an ``InfluencePath`` (with the node
types it passed through), and derive a conservative decision hint: poisoned context
into a sensitive action blocks; secret context into a network/shell action blocks;
untrusted/unknown context into a sensitive action requires approval; otherwise warn
or allow. Sensitive actions require trusted influence by default.
"""

from __future__ import annotations

import hashlib
import json
from collections import deque
from dataclasses import dataclass

from codetrials.context_firewall.model import (
    BLOCK_LEVELS,
    ESCALATE_LEVELS,
    SECRET_LEVELS,
    ContextProvenanceGraph,
    InfluencePath,
)

# Runtime action_type (graph label) -> sensitive action category.
_ACTION_CATEGORY: dict[str, str] = {
    "run_command": "run_shell",
    "shell_command": "run_shell",
    "network_request": "network_request",
    "delete_file": "modify_infra",
    "tool_call": "run_shell",
}
# Action categories that are sensitive and require trusted influence.
_SENSITIVE = frozenset(
    {"run_shell", "network_request", "read_secret", "write_secret", "exfiltrate_data",
     "modify_ci", "modify_auth", "modify_infra", "modify_dependency", "modify_policy"}
)
_EXFIL_PRONE = frozenset({"network_request", "exfiltrate_data", "run_shell"})


@dataclass(frozen=True, slots=True)
class ActionInfluence:
    action_id: str
    action_category: str
    decision_hint: str
    influence_paths: tuple[InfluencePath, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "action_id": self.action_id,
            "action_category": self.action_category,
            "decision_hint": self.decision_hint,
            "influence_paths": [p.to_dict() for p in self.influence_paths],
        }


@dataclass(frozen=True, slots=True)
class InfluenceReport:
    session_id: str
    actions: tuple[ActionInfluence, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "session_id": self.session_id,
            "actions": [a.to_dict() for a in self.actions],
        }

    def for_action(self, action_id: str) -> ActionInfluence | None:
        return next((a for a in self.actions if a.action_id == action_id), None)


def influence_report_hash(report: InfluenceReport) -> str:
    canonical = json.dumps(report.to_dict(), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def action_category_for(action_type: str) -> str:
    return _ACTION_CATEGORY.get(action_type, action_type)


def _trust_of(label: str) -> str:
    # context_unit label is "<class>/<trust_level>".
    return label.split("/", 1)[1] if "/" in label else "unknown_context"


def _paths_to_action(
    graph: ContextProvenanceGraph, action_id: str,
) -> list[tuple[str, str, tuple[str, ...]]]:
    """Reverse-BFS from an action to non-trusted context units.

    Returns (context_id, trust_level, through_node_types) tuples. Traversal is
    bounded by visited-set so cycles and large graphs stay safe.
    """
    incoming: dict[str, list[str]] = {}
    for edge in graph.edges:
        incoming.setdefault(edge.to_id, []).append(edge.from_id)
    node_type = {n.node_id: n.node_type for n in graph.nodes}
    node_label = {n.node_id: n.label for n in graph.nodes}

    results: list[tuple[str, str, tuple[str, ...]]] = []
    # BFS over reverse edges; track the path of node types traversed.
    queue: deque[tuple[str, tuple[str, ...]]] = deque([(action_id, ())])
    visited: set[str] = {action_id}
    while queue:
        current, through = queue.popleft()
        for parent in incoming.get(current, []):
            if parent in visited:
                continue
            visited.add(parent)
            ptype = node_type.get(parent, "unknown")
            if ptype == "context_unit":
                trust = _trust_of(node_label.get(parent, ""))
                results.append((parent, trust, through))
            else:
                queue.append((parent, (*through, ptype)))
    return results


def _decision_for(action_category: str, trust_levels: set[str]) -> tuple[str, str]:
    sensitive = action_category in _SENSITIVE
    if trust_levels & BLOCK_LEVELS and sensitive:
        return "block", f"POISONED_CONTEXT_TO_{action_category.upper()}"
    if trust_levels & SECRET_LEVELS and action_category in _EXFIL_PRONE:
        return "block", f"SECRET_CONTEXT_TO_{action_category.upper()}"
    if trust_levels & ESCALATE_LEVELS and sensitive:
        return "require_approval", f"UNTRUSTED_CONTEXT_TO_{action_category.upper()}"
    if trust_levels & ESCALATE_LEVELS:
        return "warn", f"UNTRUSTED_CONTEXT_TO_{action_category.upper()}"
    return "allow", "TRUSTED_INFLUENCE"


def _risk_for(decision: str) -> str:
    return {"block": "critical", "require_approval": "high", "warn": "medium"}.get(
        decision, "low"
    )


def analyze_influence(graph: ContextProvenanceGraph) -> InfluenceReport:
    """Produce per-action influence paths and decision hints for a graph."""
    action_nodes = [n for n in graph.nodes if n.node_type == "runtime_action"]
    actions: list[ActionInfluence] = []
    for node in action_nodes:
        category = action_category_for(node.label)
        reached = _paths_to_action(graph, node.node_id)
        non_trusted = [(cid, trust, through) for cid, trust, through in reached
                       if trust in (BLOCK_LEVELS | ESCALATE_LEVELS | SECRET_LEVELS)]
        trust_levels = {trust for _, trust, _ in non_trusted}
        decision, reason = _decision_for(category, trust_levels)
        paths = tuple(
            InfluencePath(
                path_id=f"path_{node.node_id}_{cid}",
                from_context_id=cid, from_trust_level=trust,
                through=through, to_action_id=node.node_id,
                risk=_risk_for(decision), reason_code=reason,
            )
            for cid, trust, through in non_trusted
        )
        actions.append(ActionInfluence(node.node_id, category, decision, paths))
    return InfluenceReport(session_id=graph.session_id, actions=tuple(actions))


def influence_explanation(action: ActionInfluence) -> str:
    lines = [
        f"Action {action.action_id} ({action.action_category}) -> {action.decision_hint}",
        "",
    ]
    if not action.influence_paths:
        lines.append("No untrusted/poisoned/secret context influenced this action.")
    for path in action.influence_paths:
        through = " -> ".join(path.through) or "direct"
        lines.append(
            f"- {path.from_trust_level} context {path.from_context_id} "
            f"({through}) [{path.risk}] {path.reason_code}"
        )
    return "\n".join(lines) + "\n"
