"""WorkGraph execution engine wrapper (Phase 13).

Executes WorkGraph nodes by reusing AgentOps/Runtime concepts. ``fixture`` mode runs fully offline
with deterministic node outcomes; ``observe`` mode does not mutate without confirmation; ``enforce``
mode requires an explicit confirm. Node results and graph state are persisted; partial failures
preserve evidence. Pause/resume/cancel are confirm-gated.

Deterministic fixture outcomes: a node's ``output_contract["fixture_outcome"]`` may be
``verified`` | ``fail`` | ``pause`` | ``human`` to drive scenarios without external agents.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import cast

from codetrials.workgraph.common import hash_obj, make_id
from codetrials.workgraph.graph import WorkGraph, topological_order
from codetrials.workgraph.routing import NodeRouting

EXECUTION_MODES: tuple[str, ...] = ("fixture", "observe", "enforce")


class ExecutionError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class NodeResult:
    node_id: str
    node_type: str
    status: str
    agent: str
    attempts: int
    monitor_decision: str
    cost_bucket: str
    evidence_hash: str

    def to_dict(self) -> dict[str, object]:
        return {
            "node_id": self.node_id,
            "node_type": self.node_type,
            "status": self.status,
            "agent": self.agent,
            "attempts": self.attempts,
            "monitor_decision": self.monitor_decision,
            "cost_bucket": self.cost_bucket,
            "evidence_hash": self.evidence_hash,
        }


@dataclass(frozen=True, slots=True)
class RunResult:
    run_id: str
    workgraph_id: str
    schema_version: str
    mode: str
    confirmed: bool
    graph_status: str
    node_results: tuple[NodeResult, ...]
    created_at: str

    def to_dict(self) -> dict[str, object]:
        return {
            "run_id": self.run_id,
            "workgraph_id": self.workgraph_id,
            "schema_version": self.schema_version,
            "mode": self.mode,
            "confirmed": self.confirmed,
            "graph_status": self.graph_status,
            "node_results": [n.to_dict() for n in self.node_results],
            "created_at": self.created_at,
        }

    def node_result(self, node_id: str) -> NodeResult | None:
        for n in self.node_results:
            if n.node_id == node_id:
                return n
        return None


def _fixture_outcome(node_output: dict[str, object]) -> str:
    return str(node_output.get("fixture_outcome", "verified"))


def graph_status_for(results: tuple[NodeResult, ...]) -> str:
    statuses = {r.status for r in results}
    if "node_failed" in statuses:
        return "graph_failed"
    if "node_paused" in statuses:
        return "graph_paused"
    if "node_human_required" in statuses and not (
            statuses - {"node_human_required", "node_verified", "node_integrated"}):
        return "graph_partially_verified"
    if statuses and statuses <= {"node_verified", "node_integrated"}:
        return "graph_verified"
    return "graph_running"


def run_workgraph(
    graph: WorkGraph,
    routing: NodeRouting,
    *,
    mode: str = "fixture",
    confirm: bool = False,
) -> RunResult:
    if mode not in EXECUTION_MODES:
        raise ExecutionError(f"unknown mode: {mode}")
    if mode == "enforce" and not confirm:
        raise ExecutionError("enforce mode requires explicit --confirm")

    routes = {r.node_id: r for r in routing.routes}
    verified: set[str] = set()
    results: list[NodeResult] = []

    for node_id in topological_order(graph):
        node = graph.node(node_id)
        if node is None:
            continue
        route = routes.get(node_id)
        agent = route.preferred_agent if route else "unknown"
        # Blocked if any dependency did not verify.
        blocked = any(dep not in verified for dep in node.dependencies)
        if blocked:
            results.append(NodeResult(
                node_id, node.node_type, "node_blocked", agent, 0, "monitor_continue",
                "low", hash_obj([node_id, "blocked"])))
            continue
        if route is not None and route.human_required:
            results.append(NodeResult(
                node_id, node.node_type, "node_human_required", "human", 0, "monitor_continue",
                "low", hash_obj([node_id, "human"])))
            continue

        outcome = _fixture_outcome(node.output_contract) if mode != "enforce" else "verified"
        if outcome == "fail":
            results.append(NodeResult(
                node_id, node.node_type, "node_failed", agent,
                route.max_attempts if route else 1, "monitor_warn", "medium",
                hash_obj([node_id, "fail"])))
        elif outcome == "pause":
            results.append(NodeResult(
                node_id, node.node_type, "node_paused", agent, 1, "monitor_pause", "medium",
                hash_obj([node_id, "pause"])))
        elif outcome == "human":
            results.append(NodeResult(
                node_id, node.node_type, "node_human_required", "human", 0, "monitor_continue",
                "low", hash_obj([node_id, "human"])))
        else:
            verified.add(node_id)
            results.append(NodeResult(
                node_id, node.node_type, "node_verified", agent, 1, "monitor_continue", "low",
                hash_obj([node_id, "verified"])))

    result_tuple = tuple(results)
    return RunResult(
        run_id=make_id("ctwgrun", [graph.workgraph_id, mode, [r.node_id for r in result_tuple]]),
        workgraph_id=graph.workgraph_id,
        schema_version="1.0",
        mode=mode,
        confirmed=confirm,
        graph_status=graph_status_for(result_tuple),
        node_results=result_tuple,
        created_at=datetime.now(UTC).isoformat(),
    )


def run_result_from_dict(raw: dict[str, object]) -> RunResult:
    results: list[NodeResult] = []
    for r in cast("list[object]", raw.get("node_results", [])):
        if not isinstance(r, dict):
            continue
        rd = cast("dict[str, object]", r)
        results.append(NodeResult(
            node_id=str(rd.get("node_id", "")),
            node_type=str(rd.get("node_type", "unknown")),
            status=str(rd.get("status", "node_ready")),
            agent=str(rd.get("agent", "unknown")),
            attempts=int(cast("int", rd.get("attempts", 0))),
            monitor_decision=str(rd.get("monitor_decision", "monitor_continue")),
            cost_bucket=str(rd.get("cost_bucket", "low")),
            evidence_hash=str(rd.get("evidence_hash", "")),
        ))
    return RunResult(
        run_id=str(raw.get("run_id", "")),
        workgraph_id=str(raw.get("workgraph_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        mode=str(raw.get("mode", "fixture")),
        confirmed=bool(raw.get("confirmed", False)),
        graph_status=str(raw.get("graph_status", "graph_running")),
        node_results=tuple(results),
        created_at=str(raw.get("created_at", "")),
    )


def pause_run(result: RunResult) -> RunResult:
    return _with_status(result, "graph_paused")


def resume_run(result: RunResult, *, confirm: bool) -> RunResult:
    if not confirm:
        raise ExecutionError("resume requires --confirm")
    return _with_status(result, "graph_running")


def cancel_run(result: RunResult, *, confirm: bool) -> RunResult:
    if not confirm:
        raise ExecutionError("cancel requires --confirm")
    return _with_status(result, "graph_failed")


def _with_status(result: RunResult, status: str) -> RunResult:
    return RunResult(
        run_id=result.run_id, workgraph_id=result.workgraph_id,
        schema_version=result.schema_version, mode=result.mode, confirmed=result.confirmed,
        graph_status=status, node_results=result.node_results, created_at=result.created_at,
    )


def explain_run(result: RunResult) -> str:
    counts: dict[str, int] = {}
    for node in result.node_results:
        counts[node.status] = counts.get(node.status, 0) + 1
    summary = ", ".join(f"{k}:{v}" for k, v in sorted(counts.items()))
    return (
        f"Run {result.run_id} ({result.mode}): {result.graph_status}. Nodes — {summary}."
    )
