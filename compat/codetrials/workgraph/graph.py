"""WorkGraph schema and validation (Phase 6).

The core graph model: nodes (typed units of work with input/output/verification contracts,
dependencies, guardrails, and retry/budget policies), edges (dependency relationships), and
graph-level guardrails/budgets/approvals. Includes cycle and missing-dependency detection and a DOT
export. Public-safe: node descriptions are hashed, never inlined.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import cast

from codetrials.workgraph.common import find_forbidden_keys, make_id
from codetrials.workgraph.reasons import EDGE_TYPES, NODE_STATES, NODE_TYPES, task_category_for


def _empty_dict() -> dict[str, object]:
    return {}


@dataclass(frozen=True, slots=True)
class WorkGraphNode:
    node_id: str
    node_type: str
    task_category: str
    risk_domain: str
    description_hash: str
    input_contract: dict[str, object] = field(default_factory=_empty_dict)
    output_contract: dict[str, object] = field(default_factory=_empty_dict)
    verification_contract: dict[str, object] = field(default_factory=_empty_dict)
    preferred_agent: str | None = None
    fallback_agent: str | None = None
    guardrail_profile: str = "standard"
    dependencies: tuple[str, ...] = ()
    retry_policy: dict[str, object] = field(default_factory=_empty_dict)
    budget: dict[str, object] = field(default_factory=_empty_dict)
    status: str = "node_ready"

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["dependencies"] = list(self.dependencies)
        return data


@dataclass(frozen=True, slots=True)
class WorkGraphEdge:
    from_node: str
    to_node: str
    edge_type: str

    def to_dict(self) -> dict[str, object]:
        return {"from": self.from_node, "to": self.to_node, "edge_type": self.edge_type}


@dataclass(frozen=True, slots=True)
class WorkGraph:
    workgraph_id: str
    schema_version: str
    requirement_id: str
    repo_ref_hash: str
    nodes: tuple[WorkGraphNode, ...]
    edges: tuple[WorkGraphEdge, ...]
    global_guardrails: tuple[str, ...]
    budgets: dict[str, object]
    approval_requirements: tuple[str, ...]
    created_at: str
    status: str = "graph_draft"

    def to_dict(self) -> dict[str, object]:
        return {
            "workgraph_id": self.workgraph_id,
            "schema_version": self.schema_version,
            "requirement_id": self.requirement_id,
            "repo_ref_hash": self.repo_ref_hash,
            "nodes": [n.to_dict() for n in self.nodes],
            "edges": [e.to_dict() for e in self.edges],
            "global_guardrails": list(self.global_guardrails),
            "budgets": self.budgets,
            "approval_requirements": list(self.approval_requirements),
            "created_at": self.created_at,
            "status": self.status,
        }

    def node(self, node_id: str) -> WorkGraphNode | None:
        for n in self.nodes:
            if n.node_id == node_id:
                return n
        return None


def node_from_dict(raw: dict[str, object]) -> WorkGraphNode:
    def _d(key: str) -> dict[str, object]:
        value = raw.get(key, {})
        return cast("dict[str, object]", value) if isinstance(value, dict) else {}

    node_type = str(raw.get("node_type", "unknown"))
    return WorkGraphNode(
        node_id=str(raw.get("node_id", "")),
        node_type=node_type,
        task_category=str(raw.get("task_category", task_category_for(node_type))),
        risk_domain=str(raw.get("risk_domain", "standard")),
        description_hash=str(raw.get("description_hash", "")),
        input_contract=_d("input_contract"),
        output_contract=_d("output_contract"),
        verification_contract=_d("verification_contract"),
        preferred_agent=cast("str | None", raw.get("preferred_agent")),
        fallback_agent=cast("str | None", raw.get("fallback_agent")),
        guardrail_profile=str(raw.get("guardrail_profile", "standard")),
        dependencies=tuple(str(x) for x in cast("list[object]", raw.get("dependencies", []))),
        retry_policy=_d("retry_policy"),
        budget=_d("budget"),
        status=str(raw.get("status", "node_ready")),
    )


def edge_from_dict(raw: dict[str, object]) -> WorkGraphEdge:
    return WorkGraphEdge(
        from_node=str(raw.get("from", "")),
        to_node=str(raw.get("to", "")),
        edge_type=str(raw.get("edge_type", "depends_on")),
    )


def workgraph_from_dict(raw: dict[str, object]) -> WorkGraph:
    nodes = tuple(node_from_dict(cast("dict[str, object]", n))
                  for n in cast("list[object]", raw.get("nodes", [])) if isinstance(n, dict))
    edges = tuple(edge_from_dict(cast("dict[str, object]", e))
                  for e in cast("list[object]", raw.get("edges", [])) if isinstance(e, dict))
    budgets = raw.get("budgets", {})
    return WorkGraph(
        workgraph_id=str(raw.get("workgraph_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        requirement_id=str(raw.get("requirement_id", "")),
        repo_ref_hash=str(raw.get("repo_ref_hash", "")),
        nodes=nodes,
        edges=edges,
        global_guardrails=tuple(str(x) for x in cast("list[object]",
                                                     raw.get("global_guardrails", []))),
        budgets=cast("dict[str, object]", budgets) if isinstance(budgets, dict) else {},
        approval_requirements=tuple(str(x) for x in cast("list[object]",
                                                         raw.get("approval_requirements", []))),
        created_at=str(raw.get("created_at", "")),
        status=str(raw.get("status", "graph_draft")),
    )


def _detect_cycle(graph: WorkGraph) -> list[str]:
    ids = {n.node_id for n in graph.nodes}
    adjacency: dict[str, list[str]] = {n.node_id: [] for n in graph.nodes}
    for node in graph.nodes:
        for dep in node.dependencies:
            if dep in ids:
                adjacency[dep].append(node.node_id)
    color: dict[str, int] = dict.fromkeys(ids, 0)
    cycle: list[str] = []

    def _visit(node_id: str) -> bool:
        color[node_id] = 1
        for nxt in adjacency[node_id]:
            if color[nxt] == 1:
                cycle.append(nxt)
                return True
            if color[nxt] == 0 and _visit(nxt):
                return True
        color[node_id] = 2
        return False

    for node_id in ids:
        if color[node_id] == 0 and _visit(node_id):
            break
    return cycle


@dataclass(frozen=True, slots=True)
class GraphValidation:
    workgraph_id: str
    schema_version: str
    valid: bool
    errors: tuple[str, ...]
    warnings: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "workgraph_id": self.workgraph_id,
            "schema_version": self.schema_version,
            "valid": self.valid,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
        }


def validate_workgraph(graph: WorkGraph) -> GraphValidation:
    errors: list[str] = []
    warnings: list[str] = []
    ids = [n.node_id for n in graph.nodes]

    if not graph.workgraph_id.startswith("ctwg_"):
        errors.append("workgraph_id must start with ctwg_")
    if not graph.nodes:
        errors.append("graph has no nodes")
    if len(ids) != len(set(ids)):
        errors.append("duplicate node ids")
    for node in graph.nodes:
        if node.node_type not in NODE_TYPES:
            errors.append(f"invalid node_type: {node.node_type}")
        if node.status not in NODE_STATES:
            errors.append(f"invalid node status: {node.status}")
        for dep in node.dependencies:
            if dep not in ids:
                errors.append(f"missing dependency {dep} for node {node.node_id}")
    for edge in graph.edges:
        if edge.edge_type not in EDGE_TYPES:
            errors.append(f"invalid edge_type: {edge.edge_type}")
        if edge.from_node not in ids or edge.to_node not in ids:
            errors.append(f"edge references unknown node: {edge.from_node}->{edge.to_node}")
    cycle = _detect_cycle(graph)
    if cycle:
        errors.append(f"dependency cycle detected involving {cycle[0]}")
    if find_forbidden_keys(graph.to_dict()):
        errors.append("graph contains forbidden keys")
    if not any(n.node_type == "integration" for n in graph.nodes):
        warnings.append("graph has no integration node")

    return GraphValidation(
        workgraph_id=graph.workgraph_id,
        schema_version="1.0",
        valid=not errors,
        errors=tuple(errors),
        warnings=tuple(warnings),
    )


def topological_order(graph: WorkGraph) -> list[str]:
    """Return node ids in dependency order (raises on a cycle)."""
    ids = {n.node_id for n in graph.nodes}
    indegree: dict[str, int] = {n.node_id: 0 for n in graph.nodes}
    adjacency: dict[str, list[str]] = {n.node_id: [] for n in graph.nodes}
    for node in graph.nodes:
        for dep in node.dependencies:
            if dep in ids:
                adjacency[dep].append(node.node_id)
                indegree[node.node_id] += 1
    queue = sorted(nid for nid, deg in indegree.items() if deg == 0)
    order: list[str] = []
    while queue:
        current = queue.pop(0)
        order.append(current)
        for nxt in sorted(adjacency[current]):
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                queue.append(nxt)
        queue.sort()
    if len(order) != len(ids):
        raise ValueError("workgraph has a cycle; cannot compute topological order")
    return order


def export_dot(graph: WorkGraph) -> str:
    lines = ["digraph workgraph {", "  rankdir=LR;"]
    for node in graph.nodes:
        lines.append(f'  "{node.node_id}" [label="{node.node_type}\\n{node.status}"];')
    for node in graph.nodes:
        for dep in node.dependencies:
            lines.append(f'  "{dep}" -> "{node.node_id}";')
    lines.append("}")
    return "\n".join(lines) + "\n"


def explain_workgraph(graph: WorkGraph) -> str:
    by_type: dict[str, int] = {}
    for node in graph.nodes:
        by_type[node.node_type] = by_type.get(node.node_type, 0) + 1
    summary = ", ".join(f"{k}:{v}" for k, v in sorted(by_type.items()))
    return (
        f"WorkGraph {graph.workgraph_id} ({graph.status}): {len(graph.nodes)} nodes, "
        f"{len(graph.edges)} edges. Node types — {summary}. "
        f"Global guardrails: {', '.join(graph.global_guardrails) or 'none'}."
    )


def make_workgraph_id(requirement_id: str, nodes: tuple[WorkGraphNode, ...]) -> str:
    return make_id("ctwg", [requirement_id, [n.node_id for n in nodes]])
