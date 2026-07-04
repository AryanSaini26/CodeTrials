# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 6: WorkGraph model, validation, cycles, and DOT export."""

from __future__ import annotations

from dataclasses import replace

from codetrials.workgraph.common import find_forbidden_keys
from codetrials.workgraph.graph import (
    WorkGraphNode,
    export_dot,
    topological_order,
    validate_workgraph,
    workgraph_from_dict,
)
from tests.workgraph_fixtures import compiled


def test_valid_graph_and_topo_and_dot() -> None:
    _, graph = compiled("feature")
    validation = validate_workgraph(graph)
    assert validation.valid
    order = topological_order(graph)
    assert len(order) == len(graph.nodes)
    assert "digraph" in export_dot(graph)
    assert find_forbidden_keys(graph.to_dict()) == []


def test_missing_dependency_detected() -> None:
    _, graph = compiled("feature")
    broken = replace(graph.nodes[-1], dependencies=("node_does_not_exist",))
    bad = replace(graph, nodes=(*graph.nodes[:-1], broken))
    assert not validate_workgraph(bad).valid


def test_cycle_detected() -> None:
    a = WorkGraphNode(node_id="node_a", node_type="backend_api", task_category="backend_api",
                      risk_domain="standard", description_hash="h", dependencies=("node_b",))
    b = WorkGraphNode(node_id="node_b", node_type="backend_api", task_category="backend_api",
                      risk_domain="standard", description_hash="h", dependencies=("node_a",))
    _, graph = compiled("feature")
    cyclic = replace(graph, nodes=(a, b))
    validation = validate_workgraph(cyclic)
    assert not validation.valid
    assert any("cycle" in e for e in validation.errors)


def test_roundtrip() -> None:
    _, graph = compiled("feature")
    restored = workgraph_from_dict(graph.to_dict())
    assert restored.workgraph_id == graph.workgraph_id
    assert len(restored.nodes) == len(graph.nodes)
