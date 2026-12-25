"""Node monitor integration (Phase 14).

Aggregates per-node early-warning monitor decisions from a run, pauses risky nodes, blocks
downstream nodes when needed, and recommends fallback or human handoff. Reuses the AgentOps monitor
decision vocabulary.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.workgraph.common import make_id
from codetrials.workgraph.execute import RunResult
from codetrials.workgraph.graph import WorkGraph

_MONITOR_RANK = {
    "monitor_continue": 0, "monitor_warn": 1, "monitor_pause": 3, "monitor_switch_agent": 3,
    "monitor_require_human": 4, "monitor_rollback_attempt": 5, "monitor_block": 6,
}


@dataclass(frozen=True, slots=True)
class MonitorSummary:
    monitor_id: str
    workgraph_id: str
    schema_version: str
    graph_monitor_decision: str
    paused_nodes: tuple[str, ...]
    blocked_downstream_nodes: tuple[str, ...]
    recommended_actions: tuple[dict[str, object], ...]
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "monitor_id": self.monitor_id,
            "workgraph_id": self.workgraph_id,
            "schema_version": self.schema_version,
            "graph_monitor_decision": self.graph_monitor_decision,
            "paused_nodes": list(self.paused_nodes),
            "blocked_downstream_nodes": list(self.blocked_downstream_nodes),
            "recommended_actions": list(self.recommended_actions),
            "reason_codes": list(self.reason_codes),
        }


def _downstream(graph: WorkGraph, node_ids: set[str]) -> set[str]:
    blocked: set[str] = set()
    changed = True
    while changed:
        changed = False
        for node in graph.nodes:
            if node.node_id in blocked or node.node_id in node_ids:
                continue
            if any(dep in node_ids or dep in blocked for dep in node.dependencies):
                blocked.add(node.node_id)
                changed = True
    return blocked


def summarize_monitor(graph: WorkGraph, run: RunResult) -> MonitorSummary:
    decisions = [r.monitor_decision for r in run.node_results]
    worst = max(decisions, key=lambda d: _MONITOR_RANK.get(d, 0)) if decisions else \
        "monitor_continue"
    paused = {r.node_id for r in run.node_results
              if r.monitor_decision in {"monitor_pause", "monitor_block",
                                        "monitor_require_human"}}
    blocked = _downstream(graph, paused)
    actions: list[dict[str, object]] = []
    reason_codes: set[str] = set()
    for result in run.node_results:
        if result.monitor_decision in {"monitor_pause"}:
            actions.append({"node_id": result.node_id, "action": "switch_or_handoff",
                            "reason": "monitor paused node"})
            reason_codes.add("WORKGRAPH_NODE_MONITOR_PAUSE")
        elif result.monitor_decision == "monitor_block":
            actions.append({"node_id": result.node_id, "action": "human_handoff",
                            "reason": "monitor blocked node"})
            reason_codes.add("WORKGRAPH_NODE_MONITOR_PAUSE")
    if blocked:
        reason_codes.add("WORKGRAPH_NODE_DEPENDENCY_BLOCKED")

    return MonitorSummary(
        monitor_id=make_id("ctwgmon", [graph.workgraph_id, sorted(paused)]),
        workgraph_id=graph.workgraph_id,
        schema_version="1.0",
        graph_monitor_decision=worst,
        paused_nodes=tuple(sorted(paused)),
        blocked_downstream_nodes=tuple(sorted(blocked)),
        recommended_actions=tuple(actions),
        reason_codes=tuple(sorted(reason_codes)),
    )


def explain_monitor(summary: MonitorSummary) -> str:
    return (
        f"Monitor {summary.monitor_id}: {summary.graph_monitor_decision}. "
        f"{len(summary.paused_nodes)} paused, {len(summary.blocked_downstream_nodes)} downstream "
        f"blocked. Reason codes: {', '.join(summary.reason_codes) or 'none'}."
    )


def monitor_from_dict(raw: dict[str, object]) -> MonitorSummary:
    return MonitorSummary(
        monitor_id=str(raw.get("monitor_id", "")),
        workgraph_id=str(raw.get("workgraph_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        graph_monitor_decision=str(raw.get("graph_monitor_decision", "monitor_continue")),
        paused_nodes=tuple(str(x) for x in cast("list[object]", raw.get("paused_nodes", []))),
        blocked_downstream_nodes=tuple(
            str(x) for x in cast("list[object]", raw.get("blocked_downstream_nodes", []))),
        recommended_actions=tuple(cast("dict[str, object]", a)
                                  for a in cast("list[object]", raw.get("recommended_actions", []))
                                  if isinstance(a, dict)),
        reason_codes=tuple(str(x) for x in cast("list[object]", raw.get("reason_codes", []))),
    )
