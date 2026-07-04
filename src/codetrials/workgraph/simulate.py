"""WorkGraph simulation (Phase 9).

Simulates cost, runtime, review burden, risk, and required approvals before execution by reusing the
rollout bucket vocabulary. Sensitive graphs require approvals; low evidence lowers confidence. All
outputs are labeled estimates.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.workgraph.common import make_id
from codetrials.workgraph.graph import WorkGraph
from codetrials.workgraph.reasons import SENSITIVE_NODE_TYPES

_RANK = {"low": 1, "medium": 2, "high": 3, "critical": 4}
_BY_RANK = {1: "low", 2: "medium", 3: "high", 4: "critical"}
_HUMAN_PROFILES = frozenset({"human_required", "incident_sensitive"})


@dataclass(frozen=True, slots=True)
class WorkGraphSimulation:
    simulation_id: str
    workgraph_id: str
    schema_version: str
    estimated_cost_bucket: str
    estimated_runtime_bucket: str
    estimated_review_burden_bucket: str
    estimated_risk_bucket: str
    required_approvals: tuple[str, ...]
    bottleneck_nodes: tuple[str, ...]
    confidence: str
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "simulation_id": self.simulation_id,
            "workgraph_id": self.workgraph_id,
            "schema_version": self.schema_version,
            "estimated_cost_bucket": self.estimated_cost_bucket,
            "estimated_runtime_bucket": self.estimated_runtime_bucket,
            "estimated_review_burden_bucket": self.estimated_review_burden_bucket,
            "estimated_risk_bucket": self.estimated_risk_bucket,
            "required_approvals": list(self.required_approvals),
            "bottleneck_nodes": list(self.bottleneck_nodes),
            "confidence": self.confidence,
            "limitations": list(self.limitations),
        }


def _cost_bucket(graph: WorkGraph) -> str:
    n = len(graph.nodes)
    if n <= 3:
        return "low"
    if n <= 7:
        return "medium"
    return "high"


def _runtime_bucket(graph: WorkGraph) -> str:
    # Longest dependency chain approximates critical-path runtime.
    depth: dict[str, int] = {}
    for node in graph.nodes:
        depth[node.node_id] = 1 + max((depth.get(d, 0) for d in node.dependencies), default=0)
    longest = max(depth.values(), default=0)
    if longest <= 3:
        return "short"
    if longest <= 6:
        return "medium"
    return "long"


def _review_bucket(graph: WorkGraph) -> str:
    human = sum(1 for n in graph.nodes if n.guardrail_profile in _HUMAN_PROFILES)
    sensitive = sum(1 for n in graph.nodes if n.node_type in SENSITIVE_NODE_TYPES)
    score = human * 2 + sensitive
    if score >= 5:
        return "high"
    if score >= 2:
        return "medium"
    return "low"


def _risk_bucket(graph: WorkGraph) -> str:
    sensitive = sum(1 for n in graph.nodes if n.node_type in SENSITIVE_NODE_TYPES)
    payment = graph.nodes and any(n.risk_domain in {"payment", "auth", "security"}
                                  for n in graph.nodes)
    if payment and sensitive >= 2:
        return "critical"
    if payment or sensitive >= 2:
        return "high"
    if sensitive >= 1:
        return "medium"
    return "low"


def simulate_workgraph(graph: WorkGraph) -> WorkGraphSimulation:
    bottlenecks = tuple(
        n.node_id for n in graph.nodes
        if n.guardrail_profile in _HUMAN_PROFILES or len(n.dependencies) >= 2)
    approvals = list(graph.approval_requirements)
    risk = _risk_bucket(graph)
    if risk in {"high", "critical"} and "human_review" not in approvals:
        approvals.append("human_review")
    confidence = "low" if not graph.nodes else ("high" if len(graph.nodes) >= 5 else "medium")
    return WorkGraphSimulation(
        simulation_id=make_id("ctwgsim", [graph.workgraph_id, len(graph.nodes)]),
        workgraph_id=graph.workgraph_id,
        schema_version="1.0",
        estimated_cost_bucket=_cost_bucket(graph),
        estimated_runtime_bucket=_runtime_bucket(graph),
        estimated_review_burden_bucket=_review_bucket(graph),
        estimated_risk_bucket=risk,
        required_approvals=tuple(dict.fromkeys(approvals)),
        bottleneck_nodes=bottlenecks,
        confidence=confidence,
        limitations=(
            "Estimates are bucketed and derived from graph structure, not measured runs.",
            "Sensitive graphs conservatively require approvals.",
        ),
    )


def explain_simulation(sim: WorkGraphSimulation) -> str:
    return (
        f"Simulation {sim.simulation_id}: cost {sim.estimated_cost_bucket}, runtime "
        f"{sim.estimated_runtime_bucket}, review {sim.estimated_review_burden_bucket}, risk "
        f"{sim.estimated_risk_bucket}. Approvals: {', '.join(sim.required_approvals) or 'none'}. "
        f"Confidence {sim.confidence}."
    )


def simulation_from_dict(raw: dict[str, object]) -> WorkGraphSimulation:
    return WorkGraphSimulation(
        simulation_id=str(raw.get("simulation_id", "")),
        workgraph_id=str(raw.get("workgraph_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        estimated_cost_bucket=str(raw.get("estimated_cost_bucket", "unknown")),
        estimated_runtime_bucket=str(raw.get("estimated_runtime_bucket", "unknown")),
        estimated_review_burden_bucket=str(raw.get("estimated_review_burden_bucket", "unknown")),
        estimated_risk_bucket=str(raw.get("estimated_risk_bucket", "unknown")),
        required_approvals=tuple(str(x) for x in cast("list[object]",
                                                      raw.get("required_approvals", []))),
        bottleneck_nodes=tuple(str(x) for x in cast("list[object]",
                                                    raw.get("bottleneck_nodes", []))),
        confidence=str(raw.get("confidence", "low")),
        limitations=tuple(str(x) for x in cast("list[object]", raw.get("limitations", []))),
    )


def simulation_report_html(sim: WorkGraphSimulation) -> str:
    import html

    limits = "".join(f"<li>{html.escape(x)}</li>" for x in sim.limitations)
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>WorkGraph simulation</title>"
        "</head><body><h1>WorkGraph simulation</h1>"
        "<table border='1' cellpadding='6'>"
        f"<tr><td>Cost</td><td>{html.escape(sim.estimated_cost_bucket)}</td></tr>"
        f"<tr><td>Runtime</td><td>{html.escape(sim.estimated_runtime_bucket)}</td></tr>"
        f"<tr><td>Review burden</td><td>{html.escape(sim.estimated_review_burden_bucket)}</td></tr>"
        f"<tr><td>Risk</td><td>{html.escape(sim.estimated_risk_bucket)}</td></tr>"
        f"<tr><td>Confidence</td><td>{html.escape(sim.confidence)}</td></tr></table>"
        f"<h2>Limitations</h2><ul>{limits}</ul>"
        "<p><em>Bucketed estimates from graph structure.</em></p></body></html>\n"
    )
