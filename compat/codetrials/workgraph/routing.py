"""Node routing through AgentOps (Phase 10).

Routes each WorkGraph node to a preferred and fallback agent by mapping the node type to an AgentOps
task category and applying the local AgentOps trust model when present (falling back to a
deterministic default otherwise). Sensitive nodes and human-required guardrails route to human
ownership. Reason codes and evidence hashes are preserved.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.workgraph.common import hash_obj, make_id
from codetrials.workgraph.graph import WorkGraph, WorkGraphNode
from codetrials.workgraph.reasons import SENSITIVE_NODE_TYPES

# Deterministic default agent per task category (used when no local trust model is available).
_DEFAULT_AGENT: dict[str, str] = {
    "docs": "claude-code",
    "test_generation": "codex",
    "bugfix": "cursor",
    "backend_api": "cursor",
    "frontend_ui": "copilot",
    "database_change": "internal",
    "security_fix": "internal",
    "dependency_update": "codex",
    "ci_change": "internal",
    "performance": "claude-code",
    "unknown": "claude-code",
}
_FALLBACK_AGENT = "claude-code"
_HUMAN_PROFILES = frozenset({"human_required", "incident_sensitive", "blocked"})


@dataclass(frozen=True, slots=True)
class NodeRoute:
    node_id: str
    node_type: str
    task_category: str
    preferred_agent: str
    fallback_agent: str
    max_attempts: int
    guardrail_profile: str
    human_required: bool
    reason_codes: tuple[str, ...]
    evidence_hashes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "node_id": self.node_id,
            "node_type": self.node_type,
            "task_category": self.task_category,
            "preferred_agent": self.preferred_agent,
            "fallback_agent": self.fallback_agent,
            "max_attempts": self.max_attempts,
            "guardrail_profile": self.guardrail_profile,
            "human_required": self.human_required,
            "reason_codes": list(self.reason_codes),
            "evidence_hashes": list(self.evidence_hashes),
        }


@dataclass(frozen=True, slots=True)
class NodeRouting:
    routing_id: str
    workgraph_id: str
    schema_version: str
    routes: tuple[NodeRoute, ...]
    confidence: str

    def to_dict(self) -> dict[str, object]:
        return {
            "routing_id": self.routing_id,
            "workgraph_id": self.workgraph_id,
            "schema_version": self.schema_version,
            "routes": [r.to_dict() for r in self.routes],
            "confidence": self.confidence,
        }


def _trust_preferred(
    repo_root: Path | None, task_category: str
) -> tuple[str | None, str]:
    """Return (preferred_agent, confidence) from the local AgentOps trust model if available."""
    if repo_root is None:
        return None, "low"
    try:
        from codetrials.agentops.store import load_latest

        raw = load_latest(repo_root, "trust-model.json")
        if not isinstance(raw, dict):
            return None, "low"
        profiles = cast("list[dict[str, object]]",
                        cast("dict[str, object]", raw).get("agent_profiles", []))
        best: tuple[str, int, str] | None = None
        rank = {"trust_high": 3, "trust_medium": 2, "trust_low": 1,
                "trust_insufficient_evidence": 0}
        for profile in profiles:
            if str(profile.get("task_category")) != task_category:
                continue
            level = rank.get(str(profile.get("trust_level")), 0)
            if best is None or level > best[1]:
                best = (str(profile.get("agent_id")), level, str(profile.get("confidence", "low")))
        if best and best[1] >= 2:
            return best[0], best[2]
    except Exception:  # pragma: no cover - defensive
        return None, "low"
    return None, "low"


def _route_node(node: WorkGraphNode, repo_root: Path | None) -> NodeRoute:
    reason_codes: list[str] = []
    sensitive = (node.node_type in SENSITIVE_NODE_TYPES
                 or node.guardrail_profile in _HUMAN_PROFILES)
    trusted, _confidence = _trust_preferred(repo_root, node.task_category)

    if sensitive:
        reason_codes.append("WORKGRAPH_HIGH_RISK_SCOPE")
        preferred = "human"
        fallback = "human"
        human_required = True
    elif trusted is not None:
        preferred = trusted
        fallback = _DEFAULT_AGENT.get(node.task_category, _FALLBACK_AGENT)
        human_required = False
    else:
        preferred = _DEFAULT_AGENT.get(node.task_category, _FALLBACK_AGENT)
        fallback = _FALLBACK_AGENT
        human_required = False
        if node.task_category == "unknown":
            reason_codes.append("WORKGRAPH_NODE_LOW_TRUST_AGENT")
            human_required = True
            preferred = "human"

    if fallback == preferred:
        fallback = "human"
    max_attempts = 1 if human_required else int(
        cast("int", node.retry_policy.get("max_attempts", 2)))
    return NodeRoute(
        node_id=node.node_id,
        node_type=node.node_type,
        task_category=node.task_category,
        preferred_agent=preferred,
        fallback_agent=fallback,
        max_attempts=max_attempts,
        guardrail_profile=node.guardrail_profile,
        human_required=human_required,
        reason_codes=tuple(reason_codes),
        evidence_hashes=(hash_obj([node.node_id, node.task_category, preferred]),),
    )


def route_workgraph(graph: WorkGraph, repo_root: Path | None = None) -> NodeRouting:
    routes = tuple(_route_node(node, repo_root) for node in graph.nodes)
    human = sum(1 for r in routes if r.human_required)
    confidence = "high" if repo_root is not None and human < len(routes) else "medium"
    return NodeRouting(
        routing_id=make_id("ctwgroute", [graph.workgraph_id, [r.node_id for r in routes]]),
        workgraph_id=graph.workgraph_id,
        schema_version="1.0",
        routes=routes,
        confidence=confidence,
    )


def apply_routing(graph: WorkGraph, routing: NodeRouting) -> WorkGraph:
    """Return a copy of ``graph`` with routing decisions applied to each node."""
    by_id = {r.node_id: r for r in routing.routes}
    updated: list[WorkGraphNode] = []
    for node in graph.nodes:
        route = by_id.get(node.node_id)
        if route is None:
            updated.append(node)
            continue
        updated.append(WorkGraphNode(
            node_id=node.node_id, node_type=node.node_type, task_category=node.task_category,
            risk_domain=node.risk_domain, description_hash=node.description_hash,
            input_contract=node.input_contract, output_contract=node.output_contract,
            verification_contract=node.verification_contract,
            preferred_agent=route.preferred_agent, fallback_agent=route.fallback_agent,
            guardrail_profile=node.guardrail_profile, dependencies=node.dependencies,
            retry_policy=node.retry_policy, budget=node.budget,
            status="node_human_required" if route.human_required else node.status,
        ))
    return WorkGraph(
        workgraph_id=graph.workgraph_id, schema_version=graph.schema_version,
        requirement_id=graph.requirement_id, repo_ref_hash=graph.repo_ref_hash,
        nodes=tuple(updated), edges=graph.edges, global_guardrails=graph.global_guardrails,
        budgets=graph.budgets, approval_requirements=graph.approval_requirements,
        created_at=graph.created_at, status="graph_routed",
    )


def explain_routing(routing: NodeRouting) -> str:
    human = [r.node_id for r in routing.routes if r.human_required]
    return (
        f"Routing {routing.routing_id}: {len(routing.routes)} nodes routed; "
        f"{len(human)} require human ownership. Confidence {routing.confidence}."
    )


def routing_from_dict(raw: dict[str, object]) -> NodeRouting:
    routes: list[NodeRoute] = []
    for r in cast("list[object]", raw.get("routes", [])):
        if not isinstance(r, dict):
            continue
        rd = cast("dict[str, object]", r)
        routes.append(NodeRoute(
            node_id=str(rd.get("node_id", "")),
            node_type=str(rd.get("node_type", "unknown")),
            task_category=str(rd.get("task_category", "unknown")),
            preferred_agent=str(rd.get("preferred_agent", "")),
            fallback_agent=str(rd.get("fallback_agent", "")),
            max_attempts=int(cast("int", rd.get("max_attempts", 1))),
            guardrail_profile=str(rd.get("guardrail_profile", "standard")),
            human_required=bool(rd.get("human_required", False)),
            reason_codes=tuple(str(x) for x in cast("list[object]", rd.get("reason_codes", []))),
            evidence_hashes=tuple(str(x) for x in cast("list[object]",
                                                       rd.get("evidence_hashes", []))),
        ))
    return NodeRouting(
        routing_id=str(raw.get("routing_id", "")),
        workgraph_id=str(raw.get("workgraph_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        routes=tuple(routes),
        confidence=str(raw.get("confidence", "low")),
    )
