"""Execution plan and scheduler (Phase 12).

Produces an execution schedule that respects graph dependencies: topological levels for parallel vs.
sequential execution, blocked nodes when upstream verification is required, approval gates, human
handoff gates, a max-concurrency limit, and a cost budget.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.workgraph.common import make_id
from codetrials.workgraph.graph import WorkGraph


@dataclass(frozen=True, slots=True)
class ExecutionPlan:
    plan_id: str
    workgraph_id: str
    schema_version: str
    levels: tuple[tuple[str, ...], ...]
    approval_gated_nodes: tuple[str, ...]
    human_gated_nodes: tuple[str, ...]
    max_concurrency: int
    cost_budget_bucket: str

    def to_dict(self) -> dict[str, object]:
        return {
            "plan_id": self.plan_id,
            "workgraph_id": self.workgraph_id,
            "schema_version": self.schema_version,
            "levels": [list(level) for level in self.levels],
            "approval_gated_nodes": list(self.approval_gated_nodes),
            "human_gated_nodes": list(self.human_gated_nodes),
            "max_concurrency": self.max_concurrency,
            "cost_budget_bucket": self.cost_budget_bucket,
        }


def _levels(graph: WorkGraph) -> tuple[tuple[str, ...], ...]:
    depth: dict[str, int] = {}

    def _depth(node_id: str, seen: frozenset[str]) -> int:
        if node_id in depth:
            return depth[node_id]
        node = graph.node(node_id)
        if node is None or not node.dependencies or node_id in seen:
            depth[node_id] = 0
            return 0
        value = 1 + max(_depth(d, seen | {node_id}) for d in node.dependencies)
        depth[node_id] = value
        return value

    for node in graph.nodes:
        _depth(node.node_id, frozenset())
    by_level: dict[int, list[str]] = {}
    for node in graph.nodes:
        by_level.setdefault(depth[node.node_id], []).append(node.node_id)
    return tuple(tuple(sorted(by_level[level])) for level in sorted(by_level))


def build_execution_plan(graph: WorkGraph) -> ExecutionPlan:
    human = tuple(n.node_id for n in graph.nodes
                  if n.status == "node_human_required"
                  or n.guardrail_profile in {"human_required", "incident_sensitive"})
    approval = tuple(n.node_id for n in graph.nodes
                     if n.guardrail_profile in {"release_assurance_required",
                                                "workgraph_release_gate_required"})
    budget = graph.budgets
    return ExecutionPlan(
        plan_id=make_id("ctwgexec", [graph.workgraph_id, [n.node_id for n in graph.nodes]]),
        workgraph_id=graph.workgraph_id,
        schema_version="1.0",
        levels=_levels(graph),
        approval_gated_nodes=approval,
        human_gated_nodes=human,
        max_concurrency=int(cast("int", budget.get("max_concurrency", 3))),
        cost_budget_bucket=str(budget.get("cost_bucket", "medium")),
    )


def scheduler_dry_run(graph: WorkGraph) -> dict[str, object]:
    plan = build_execution_plan(graph)
    parallelizable = [list(level) for level in plan.levels if len(level) > 1]
    sequential = [next(iter(level)) for level in plan.levels if len(level) == 1]
    return {
        "plan_id": plan.plan_id,
        "levels": [list(level) for level in plan.levels],
        "parallelizable_groups": parallelizable,
        "sequential_nodes": sequential,
        "approval_gated_nodes": list(plan.approval_gated_nodes),
        "human_gated_nodes": list(plan.human_gated_nodes),
        "max_concurrency": plan.max_concurrency,
    }


def explain_execution_plan(plan: ExecutionPlan) -> str:
    parallel = sum(1 for level in plan.levels if len(level) > 1)
    return (
        f"Execution plan {plan.plan_id}: {len(plan.levels)} levels ({parallel} parallelizable). "
        f"{len(plan.human_gated_nodes)} human-gated, {len(plan.approval_gated_nodes)} "
        f"approval-gated. Max concurrency {plan.max_concurrency}."
    )


def execution_plan_from_dict(raw: dict[str, object]) -> ExecutionPlan:
    levels_raw = raw.get("levels", [])
    levels: tuple[tuple[str, ...], ...] = ()
    if isinstance(levels_raw, list):
        levels = tuple(
            tuple(str(x) for x in cast("list[object]", level))
            for level in cast("list[object]", levels_raw) if isinstance(level, list))
    return ExecutionPlan(
        plan_id=str(raw.get("plan_id", "")),
        workgraph_id=str(raw.get("workgraph_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        levels=levels,
        approval_gated_nodes=tuple(str(x) for x in cast("list[object]",
                                                        raw.get("approval_gated_nodes", []))),
        human_gated_nodes=tuple(str(x) for x in cast("list[object]",
                                                     raw.get("human_gated_nodes", []))),
        max_concurrency=int(cast("int", raw.get("max_concurrency", 3))),
        cost_budget_bucket=str(raw.get("cost_budget_bucket", "medium")),
    )
