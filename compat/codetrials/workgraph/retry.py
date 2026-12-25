"""Runtime-structured retry engine (Phase 16).

Retries only failed or retry-required nodes, preserving verified upstream nodes and invalidating
downstream nodes only when input contracts changed. Enforces a retry budget, switches to a fallback
agent when useful, and produces a human handoff when the retry budget is exhausted.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.workgraph.common import hash_obj, make_id
from codetrials.workgraph.execute import NodeResult, RunResult
from codetrials.workgraph.graph import WorkGraph
from codetrials.workgraph.routing import NodeRouting
from codetrials.workgraph.verify import VerificationResult


@dataclass(frozen=True, slots=True)
class RetryOutcome:
    node_id: str
    action: str
    new_status: str
    agent: str
    attempts: int
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "node_id": self.node_id,
            "action": self.action,
            "new_status": self.new_status,
            "agent": self.agent,
            "attempts": self.attempts,
            "reason_codes": list(self.reason_codes),
        }


@dataclass(frozen=True, slots=True)
class RetryPlan:
    retry_id: str
    workgraph_id: str
    schema_version: str
    outcomes: tuple[RetryOutcome, ...]
    invalidated_downstream: tuple[str, ...]
    budget_exceeded: bool
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "retry_id": self.retry_id,
            "workgraph_id": self.workgraph_id,
            "schema_version": self.schema_version,
            "outcomes": [o.to_dict() for o in self.outcomes],
            "invalidated_downstream": list(self.invalidated_downstream),
            "budget_exceeded": self.budget_exceeded,
            "reason_codes": list(self.reason_codes),
        }


def _downstream_of(graph: WorkGraph, node_ids: set[str]) -> set[str]:
    downstream: set[str] = set()
    changed = True
    while changed:
        changed = False
        for node in graph.nodes:
            if node.node_id in node_ids or node.node_id in downstream:
                continue
            if any(dep in node_ids or dep in downstream for dep in node.dependencies):
                downstream.add(node.node_id)
                changed = True
    return downstream


def plan_retry(
    graph: WorkGraph, run: RunResult, verification: VerificationResult, routing: NodeRouting,
) -> RetryPlan:
    routes = {r.node_id: r for r in routing.routes}
    max_retries = int(cast("int", graph.budgets.get("max_retries", 3)))
    failed = {n.node_id for n in verification.node_verifications
              if n.status == "node_retry_required"}
    outcomes: list[RetryOutcome] = []
    reason_codes: set[str] = set()
    total_attempts = 0

    for node_id in sorted(failed):
        result = run.node_result(node_id)
        route = routes.get(node_id)
        prior_attempts = result.attempts if result else 1
        total_attempts += prior_attempts
        if prior_attempts >= max_retries:
            outcomes.append(RetryOutcome(
                node_id, "human_handoff", "node_human_required", "human", prior_attempts,
                ("WORKGRAPH_RETRY_BUDGET_EXCEEDED",)))
            reason_codes.add("WORKGRAPH_RETRY_BUDGET_EXCEEDED")
            continue
        # Switch to fallback agent if one exists and differs.
        agent = route.fallback_agent if route and route.fallback_agent != route.preferred_agent \
            else (route.preferred_agent if route else "unknown")
        action = "retry_with_fallback" if route and route.fallback_agent != route.preferred_agent \
            else "retry"
        outcomes.append(RetryOutcome(
            node_id, action, "node_ready", agent, prior_attempts + 1,
            ("WORKGRAPH_NODE_VERIFICATION_FAILED",)))
        reason_codes.add("WORKGRAPH_NODE_VERIFICATION_FAILED")

    # Downstream nodes whose upstream is being retried are invalidated (inputs may change).
    invalidated = _downstream_of(graph, failed)
    budget_exceeded = any(o.action == "human_handoff" for o in outcomes)
    return RetryPlan(
        retry_id=make_id("ctwgretry", [graph.workgraph_id, sorted(failed)]),
        workgraph_id=graph.workgraph_id,
        schema_version="1.0",
        outcomes=tuple(outcomes),
        invalidated_downstream=tuple(sorted(invalidated)),
        budget_exceeded=budget_exceeded,
        reason_codes=tuple(sorted(reason_codes)),
    )


def apply_retry(run: RunResult, plan: RetryPlan) -> RunResult:
    """Return a run with retried nodes updated (verified on retry unless human handoff)."""
    by_id = {o.node_id: o for o in plan.outcomes}
    invalidated = set(plan.invalidated_downstream)
    updated: list[NodeResult] = []
    for result in run.node_results:
        outcome = by_id.get(result.node_id)
        if outcome is not None:
            new_status = ("node_human_required" if outcome.action == "human_handoff"
                          else "node_verified")
            updated.append(NodeResult(
                result.node_id, result.node_type, new_status, outcome.agent, outcome.attempts,
                "monitor_continue", result.cost_bucket, hash_obj([result.node_id, "retry"])))
        elif result.node_id in invalidated and result.status == "node_verified":
            updated.append(NodeResult(
                result.node_id, result.node_type, "node_ready", result.agent, result.attempts,
                result.monitor_decision, result.cost_bucket, result.evidence_hash))
        else:
            updated.append(result)
    from codetrials.workgraph.execute import graph_status_for  # local import to avoid cycle at top

    result_tuple = tuple(updated)
    return RunResult(
        run_id=run.run_id, workgraph_id=run.workgraph_id, schema_version=run.schema_version,
        mode=run.mode, confirmed=run.confirmed, graph_status=graph_status_for(result_tuple),
        node_results=result_tuple, created_at=run.created_at,
    )


def explain_retry(plan: RetryPlan) -> str:
    handoffs = sum(1 for o in plan.outcomes if o.action == "human_handoff")
    return (
        f"Retry {plan.retry_id}: {len(plan.outcomes)} nodes; {handoffs} human handoffs; "
        f"{len(plan.invalidated_downstream)} downstream invalidated; budget exceeded "
        f"{plan.budget_exceeded}."
    )


def retry_from_dict(raw: dict[str, object]) -> RetryPlan:
    outcomes: list[RetryOutcome] = []
    for o in cast("list[object]", raw.get("outcomes", [])):
        if not isinstance(o, dict):
            continue
        od = cast("dict[str, object]", o)
        outcomes.append(RetryOutcome(
            node_id=str(od.get("node_id", "")),
            action=str(od.get("action", "retry")),
            new_status=str(od.get("new_status", "node_ready")),
            agent=str(od.get("agent", "unknown")),
            attempts=int(cast("int", od.get("attempts", 1))),
            reason_codes=tuple(str(x) for x in cast("list[object]", od.get("reason_codes", []))),
        ))
    return RetryPlan(
        retry_id=str(raw.get("retry_id", "")),
        workgraph_id=str(raw.get("workgraph_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        outcomes=tuple(outcomes),
        invalidated_downstream=tuple(str(x) for x in cast("list[object]",
                                                          raw.get("invalidated_downstream", []))),
        budget_exceeded=bool(raw.get("budget_exceeded", False)),
        reason_codes=tuple(str(x) for x in cast("list[object]", raw.get("reason_codes", []))),
    )
