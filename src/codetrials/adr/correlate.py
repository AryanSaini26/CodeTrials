"""ADR correlation graph (Phase 19).

Links detections that share an agent, session, tool, category, or fingerprint into a correlation
graph, then groups connected detections into incident candidates (clusters). Weak correlations carry
low confidence; conflicting or singleton detections are represented honestly.
"""

from __future__ import annotations

from typing import cast

from codetrials.adr.common import hash_obj, make_id

SCHEMA_VERSION = "1.0"

LINK_TYPES: tuple[str, ...] = (
    "same_agent",
    "same_session",
    "same_tool",
    "same_credential_lease",
    "same_workgraph_node",
    "same_github_pr_bucket",
    "same_mcp_server_bucket",
    "same_data_flow_path",
    "same_redteam_scenario",
    "same_incident_fingerprint",
)

_LINK_CONFIDENCE: dict[str, str] = {
    "same_session": "high",
    "same_agent": "high",
    "same_incident_fingerprint": "medium",
    "same_redteam_scenario": "medium",
    "same_data_flow_path": "medium",
    "same_tool": "medium",
}


def _nodes_from_results(
    detection_results: dict[str, object], sessions: list[dict[str, object]] | None
) -> list[dict[str, object]]:
    agent_by_session: dict[str, str] = {}
    for session in sessions or []:
        sid = str(session.get("session_id"))
        agent_by_session[sid] = str(session.get("agent_identity_hash", "unknown"))
    nodes: list[dict[str, object]] = []
    for result in cast("list[dict[str, object]]", detection_results.get("results", []) or []):
        session_id = str(result.get("session_id"))
        for detection in cast("list[dict[str, object]]", result.get("detections", []) or []):
            name = str(detection.get("name"))
            nodes.append({
                "node_id": make_id("ctadrnode", {"session": session_id, "name": name}),
                "session_id": session_id,
                "agent_identity_hash": agent_by_session.get(session_id, "unknown"),
                "detection_category": detection.get("detection_category"),
                "severity": detection.get("severity"),
                "name": name,
            })
    return nodes


def _edges(nodes: list[dict[str, object]]) -> list[dict[str, object]]:
    edges: list[dict[str, object]] = []
    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            a, b = nodes[i], nodes[j]
            links: list[str] = []
            if a["session_id"] == b["session_id"]:
                links.append("same_session")
            if a["agent_identity_hash"] == b["agent_identity_hash"] != "unknown":
                links.append("same_agent")
            if a["detection_category"] == b["detection_category"]:
                links.append("same_incident_fingerprint")
            for link in links:
                edges.append({
                    "source": a["node_id"],
                    "target": b["node_id"],
                    "link_type": link,
                    "confidence": _LINK_CONFIDENCE.get(link, "low"),
                })
    return edges


def _clusters(
    nodes: list[dict[str, object]], edges: list[dict[str, object]]
) -> list[dict[str, object]]:
    parent: dict[str, str] = {str(n["node_id"]): str(n["node_id"]) for n in nodes}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x: str, y: str) -> None:
        parent[find(x)] = find(y)

    link_types: dict[str, set[str]] = {}
    for edge in edges:
        union(str(edge["source"]), str(edge["target"]))
    for edge in edges:
        root = find(str(edge["source"]))
        link_types.setdefault(root, set()).add(str(edge["link_type"]))

    groups: dict[str, list[dict[str, object]]] = {}
    for node in nodes:
        groups.setdefault(find(str(node["node_id"])), []).append(node)

    severity_rank = {"low": 1, "medium": 2, "high": 3, "critical": 4}
    clusters: list[dict[str, object]] = []
    for root, members in sorted(groups.items()):
        node_ids = sorted(str(m["node_id"]) for m in members)
        types = sorted(link_types.get(root, set()))
        severity = max(
            (str(m["severity"]) for m in members),
            key=lambda s: severity_rank.get(s, 0), default="low")
        if len(members) == 1:
            confidence = "low"
        elif "same_session" in types or "same_agent" in types:
            confidence = "high" if len(types) >= 2 else "medium"
        else:
            confidence = "low"
        clusters.append({
            "cluster_id": make_id("ctadrclus", node_ids),
            "node_ids": node_ids,
            "node_count": len(members),
            "link_types": types,
            "severity": severity,
            "confidence": confidence,
            "categories": sorted({str(m["detection_category"]) for m in members}),
        })
    return clusters


def correlate(
    detection_results: dict[str, object], sessions: list[dict[str, object]] | None = None
) -> dict[str, object]:
    """Build a correlation graph from detection results (and optional sessions for agent links)."""
    nodes = _nodes_from_results(detection_results, sessions)
    edges = _edges(nodes)
    clusters = _clusters(nodes, edges)
    graph: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "adr_correlation_graph",
        "node_count": len(nodes),
        "edge_count": len(edges),
        "cluster_count": len(clusters),
        "nodes": nodes,
        "edges": edges,
        "clusters": clusters,
    }
    graph["graph_hash"] = hash_obj({"nodes": nodes, "edges": edges})
    return graph


def explain_graph(graph: dict[str, object]) -> dict[str, object]:
    clusters = cast("list[dict[str, object]]", graph.get("clusters", []) or [])
    return {
        "node_count": graph.get("node_count"),
        "edge_count": graph.get("edge_count"),
        "cluster_count": graph.get("cluster_count"),
        "multi_signal_clusters": sum(1 for c in clusters if int(cast("int", c["node_count"])) > 1),
        "confidence_breakdown": {
            bucket: sum(1 for c in clusters if c.get("confidence") == bucket)
            for bucket in ("low", "medium", "high")
        },
    }
