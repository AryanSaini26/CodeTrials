# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 10: node routing through AgentOps."""

from __future__ import annotations

from codetrials.workgraph.common import find_forbidden_keys
from codetrials.workgraph.routing import apply_routing, route_workgraph, routing_from_dict
from tests.workgraph_fixtures import compiled


def test_sensitive_nodes_route_to_human() -> None:
    _, graph = compiled("security")
    routing = route_workgraph(graph)
    human = [r for r in routing.routes if r.human_required]
    assert human
    assert all(r.preferred_agent == "human" for r in human)


def test_docs_nodes_route_to_agent() -> None:
    _, graph = compiled("docs")
    routing = route_workgraph(graph)
    docs = [r for r in routing.routes if r.task_category == "docs"]
    assert docs and all(not r.human_required for r in docs)


def test_apply_and_roundtrip_public_safe() -> None:
    _, graph = compiled("feature")
    routing = route_workgraph(graph)
    routed = apply_routing(graph, routing)
    assert routed.status == "graph_routed"
    assert find_forbidden_keys(routing.to_dict()) == []
    assert routing_from_dict(routing.to_dict()).routing_id == routing.routing_id
    for route in routing.routes:
        assert route.fallback_agent
