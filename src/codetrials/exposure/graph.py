"""Source-free Agentic Exposure Graph model (Phase 4).

Models the exposure graph — nodes (agents, delegations, envelopes, credentials, MCP servers/tools,
GitHub/CI scopes, changes, gateway decisions, ADR incidents, trust gaps, proofs, policies) and edges
(delegated_to, authorized_for, can_use_tool, …) — as source-free hashes and categories. Nodes and
edges carry only hashes, categories, and risk buckets. The DOT export uses hashes/categories only.
No node labels, names, URLs, repo names, paths, or secrets.
"""

from __future__ import annotations

from typing import cast

from codetrials.exposure.common import find_forbidden_keys, hash_obj, make_id, sha
from codetrials.exposure.reasons import EDGE_CATEGORIES, NODE_CATEGORIES, RISK_BUCKETS

SCHEMA_VERSION = "1.0"


def _enum(value: object, allowed: tuple[str, ...], default: str = "unknown") -> str:
    text = str(value)
    return text if text in allowed else default


def make_node(
    category: str, key: str, *, risk_bucket: str = "unknown",
    attributes: dict[str, str] | None = None,
) -> dict[str, object]:
    """Build a source-free exposure graph node. ``key`` is hashed; never stored raw."""
    node_category = _enum(category, NODE_CATEGORIES)
    node_hash = sha(f"{node_category}:{key}")
    node: dict[str, object] = {
        "node_hash": node_hash,
        "node_category": node_category,
        "risk_bucket": _enum(risk_bucket, RISK_BUCKETS),
    }
    if attributes:
        # Attributes are bucket/category values only; keys are inert bucket names.
        node["attributes"] = {str(k): str(v) for k, v in sorted(attributes.items())}
    return node


def make_edge(
    category: str, source_hash: str, target_hash: str, *, status_bucket: str = "unknown",
) -> dict[str, object]:
    """Build a source-free exposure graph edge between two node hashes."""
    edge_category = _enum(category, EDGE_CATEGORIES)
    edge_hash = sha(f"{edge_category}:{source_hash}->{target_hash}")
    return {
        "edge_hash": edge_hash,
        "edge_category": edge_category,
        "source_hash": source_hash,
        "target_hash": target_hash,
        "status_bucket": status_bucket,
    }


def build_graph(
    nodes: list[dict[str, object]],
    edges: list[dict[str, object]],
    *,
    sources: list[str] | None = None,
    label: str = "local_demo",
) -> dict[str, object]:
    """Assemble nodes and edges into a source-free exposure graph."""
    # Deduplicate nodes by hash and edges by hash.
    seen_nodes: dict[str, dict[str, object]] = {}
    for node in nodes:
        node_hash = str(node.get("node_hash", ""))
        if node_hash and node_hash not in seen_nodes:
            seen_nodes[node_hash] = node
    node_hashes = set(seen_nodes)
    seen_edges: dict[str, dict[str, object]] = {}
    for edge in edges:
        edge_hash = str(edge.get("edge_hash", ""))
        # Drop dangling edges whose endpoints are not present.
        if str(edge.get("source_hash")) not in node_hashes:
            continue
        if str(edge.get("target_hash")) not in node_hashes:
            continue
        if edge_hash and edge_hash not in seen_edges:
            seen_edges[edge_hash] = edge

    unique_nodes = sorted(seen_nodes.values(), key=lambda n: str(n.get("node_hash")))
    unique_edges = sorted(seen_edges.values(), key=lambda e: str(e.get("edge_hash")))
    by_category: dict[str, int] = {}
    for node in unique_nodes:
        cat = str(node.get("node_category", "unknown"))
        by_category[cat] = by_category.get(cat, 0) + 1

    source_list = sorted(set(sources or []))
    graph: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "sources": source_list,
        "node_count": len(unique_nodes),
        "edge_count": len(unique_edges),
        "nodes_by_category": dict(sorted(by_category.items())),
        "nodes": unique_nodes,
        "edges": unique_edges,
        "state": "exposure_low" if unique_nodes else "exposure_insufficient_evidence",
        "reason_code": "EXPOSURE_GRAPH_READY" if unique_nodes else "EXPOSURE_GRAPH_SOURCE_MISSING",
    }
    graph["exposure_graph_hash"] = hash_obj(
        {"nodes": unique_nodes, "edges": unique_edges, "sources": source_list})
    graph["graph_id"] = make_id("ctexpgraph", str(graph["exposure_graph_hash"]))
    graph["artifact_hash"] = hash_obj(graph)
    if find_forbidden_keys(graph):
        graph["reason_code"] = "EXPOSURE_PRIVACY_VIOLATION"
    return graph


def build_from_fixture(raw: object, *, label: str = "local_demo") -> dict[str, object]:
    """Build an exposure graph from a source-free fixture of node/edge specs.

    Node specs: ``{"id": <local id>, "category": <node category>, "key": <hashed key>,
    "risk_bucket": <bucket>}``. Edge specs: ``{"category": <edge category>, "source": <node id>,
    "target": <node id>, "status_bucket": <bucket>}``. Local ids are resolved to node hashes and
    never persisted.
    """
    data = cast("dict[str, object]", raw) if isinstance(raw, dict) else {}
    id_to_hash: dict[str, str] = {}
    nodes: list[dict[str, object]] = []
    for spec in cast("list[object]", data.get("nodes", [])):
        if not isinstance(spec, dict):
            continue
        s = cast("dict[str, object]", spec)
        category = str(s.get("category", "unknown"))
        key = str(s.get("key", s.get("id", hash_obj(s))))
        node = make_node(category, key, risk_bucket=str(s.get("risk_bucket", "unknown")))
        local_id = str(s.get("id", key))
        id_to_hash[local_id] = str(node["node_hash"])
        nodes.append(node)
    edges: list[dict[str, object]] = []
    for spec in cast("list[object]", data.get("edges", [])):
        if not isinstance(spec, dict):
            continue
        s = cast("dict[str, object]", spec)
        source = id_to_hash.get(str(s.get("source")), "")
        target = id_to_hash.get(str(s.get("target")), "")
        if not source or not target:
            continue
        edges.append(make_edge(
            str(s.get("category", "unknown")), source, target,
            status_bucket=str(s.get("status_bucket", "unknown"))))
    sources = [str(x) for x in cast("list[object]", data.get("sources", []))]
    fixture_label = str(data.get("label", label))
    return build_graph(nodes, edges, sources=sources, label=fixture_label)


def build_from_repo(
    repo_root: object, *, sources: list[str] | None = None, label: str = "local_demo",
) -> dict[str, object]:
    """Build an exposure graph from available source-free artifacts in a repo.

    Source adapters (Phase 5) populate the nodes/edges via ``collect``; until they are wired, or
    when no adapter produces evidence, the graph is honestly reported as source-missing rather than
    fabricated.
    """
    collected_nodes, collected_edges, used_sources = collect(repo_root, sources=sources)
    return build_graph(collected_nodes, collected_edges, sources=used_sources, label=label)


def collect(
    repo_root: object, *, sources: list[str] | None = None,
) -> tuple[list[dict[str, object]], list[dict[str, object]], list[str]]:
    """Collect source-free nodes/edges from existing CodeTrials artifacts.

    Phase 5 source adapters extend this. The default returns no evidence so a graph built from an
    empty workspace is honestly source-missing.
    """
    _ = (repo_root, sources)
    return [], [], []


def validate_graph(graph: object) -> dict[str, object]:
    if not isinstance(graph, dict):
        return {"valid": False, "forbidden": [], "state": "exposure_unknown",
                "reason_code": "EXPOSURE_GRAPH_INVALID"}
    data = cast("dict[str, object]", graph)
    nodes = data.get("nodes")
    edges = data.get("edges")
    structural = isinstance(nodes, list) and isinstance(edges, list)
    forbidden = find_forbidden_keys(data)
    node_hashes: set[str] = set()
    bad_nodes = 0
    if isinstance(nodes, list):
        for node in cast("list[object]", nodes):
            if isinstance(node, dict):
                n = cast("dict[str, object]", node)
                node_hashes.add(str(n.get("node_hash")))
                if n.get("node_category") not in NODE_CATEGORIES:
                    bad_nodes += 1
    dangling = 0
    if isinstance(edges, list):
        for edge in cast("list[object]", edges):
            if isinstance(edge, dict):
                e = cast("dict[str, object]", edge)
                if (str(e.get("source_hash")) not in node_hashes
                        or str(e.get("target_hash")) not in node_hashes):
                    dangling += 1
                if e.get("edge_category") not in EDGE_CATEGORIES:
                    bad_nodes += 1
    ok = structural and not forbidden and not bad_nodes and not dangling
    return {
        "valid": ok,
        "forbidden": forbidden,
        "bad_elements": bad_nodes,
        "dangling_edges": dangling,
        "state": "exposure_low" if ok else "exposure_unknown",
        "reason_code": (
            "EXPOSURE_GRAPH_READY" if ok else (
                "EXPOSURE_PRIVACY_VIOLATION" if forbidden else "EXPOSURE_GRAPH_INVALID")),
    }


def to_dot(graph: object) -> str:
    """Export the exposure graph as a source-free Graphviz DOT (hashes/categories only)."""
    data = cast("dict[str, object]", graph) if isinstance(graph, dict) else {}
    lines = ["digraph exposure_graph {", "  rankdir=LR;", '  node [shape=box];']
    for node in cast("list[object]", data.get("nodes", [])):
        if isinstance(node, dict):
            n = cast("dict[str, object]", node)
            node_id = str(n.get("node_hash", ""))[:12]
            category = str(n.get("node_category", "unknown"))
            risk = str(n.get("risk_bucket", "unknown"))
            lines.append(f'  "{node_id}" [label="{category}\\n{risk}"];')
    for edge in cast("list[object]", data.get("edges", [])):
        if isinstance(edge, dict):
            e = cast("dict[str, object]", edge)
            src = str(e.get("source_hash", ""))[:12]
            dst = str(e.get("target_hash", ""))[:12]
            category = str(e.get("edge_category", "unknown"))
            lines.append(f'  "{src}" -> "{dst}" [label="{category}"];')
    lines.append("}")
    return "\n".join(lines) + "\n"


def explain_graph(graph: object) -> str:
    if not isinstance(graph, dict):
        return "Exposure graph: unknown."
    data = cast("dict[str, object]", graph)
    sources = ", ".join(str(s) for s in cast("list[object]", data.get("sources", []))) or "none"
    return (
        f"Exposure graph: {data.get('node_count', 0)} node(s), {data.get('edge_count', 0)} edge(s) "
        f"from source(s) [{sources}]. "
        "Hashes, categories, and risk buckets only — no names, URLs, repo names, paths, or secrets."
    )
