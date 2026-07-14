# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 3: exposure graph model."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.exposure.common import find_forbidden_keys
from codetrials.exposure.graph import (
    build_from_fixture,
    build_from_repo,
    build_graph,
    explain_graph,
    make_edge,
    make_node,
    to_dot,
    validate_graph,
)

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "exposure"


def _graph() -> dict[str, object]:
    return build_from_fixture(
        json.loads((_FIX / "graphs" / "sample-graph.json").read_text(encoding="utf-8")))


def test_fixture_graph_builds_source_free() -> None:
    graph = _graph()
    assert graph["node_count"] == 13
    assert graph["edge_count"] == 12
    assert graph["reason_code"] == "EXPOSURE_GRAPH_READY"
    assert validate_graph(graph)["valid"] is True
    assert find_forbidden_keys(graph) == []
    blob = json.dumps(graph)
    for leak in ("agent-alpha", "tool-network", "cred-broad"):
        assert leak not in blob


def test_nodes_by_category_counts() -> None:
    graph = _graph()
    counts = graph["nodes_by_category"]
    assert counts["agent_identity"] == 1
    assert counts["mcp_tool"] == 1


def test_make_node_and_edge_hash_stability() -> None:
    a = make_node("agent_identity", "x", risk_bucket="high")
    b = make_node("agent_identity", "x", risk_bucket="high")
    assert a["node_hash"] == b["node_hash"]
    edge = make_edge("delegated_to", str(a["node_hash"]), str(b["node_hash"]))
    assert edge["edge_category"] == "delegated_to"


def test_bad_category_becomes_unknown() -> None:
    node = make_node("not_a_category", "x")
    assert node["node_category"] == "unknown"


def test_dangling_edges_dropped() -> None:
    nodes = [make_node("agent_identity", "a")]
    edges = [make_edge("delegated_to", "missing_src", "missing_tgt")]
    graph = build_graph(nodes, edges)
    assert graph["edge_count"] == 0


def test_empty_repo_is_source_missing() -> None:
    graph = build_from_repo("/tmp/nonexistent-repo")
    assert graph["node_count"] == 0
    assert graph["reason_code"] == "EXPOSURE_GRAPH_SOURCE_MISSING"


def test_dot_export_source_free() -> None:
    dot = to_dot(_graph())
    assert dot.startswith("digraph exposure_graph")
    for leak in ("agent-alpha", "tool-network"):
        assert leak not in dot


def test_validate_rejects_privacy_violation() -> None:
    graph = {**_graph(), "repo_name": "acme/app"}
    result = validate_graph(graph)
    assert result["reason_code"] == "EXPOSURE_PRIVACY_VIOLATION"


def test_validate_rejects_dangling_and_bad_category() -> None:
    bad = {"nodes": [{"node_hash": "h1", "node_category": "nope"}],
           "edges": [{"edge_hash": "e1", "edge_category": "delegated_to",
                      "source_hash": "h1", "target_hash": "h_missing"}]}
    result = validate_graph(bad)
    assert result["valid"] is False


def test_explain_is_source_free() -> None:
    assert "hashes, categories" in explain_graph(_graph()).lower()
