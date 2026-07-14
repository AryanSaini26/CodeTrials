"""Source-free exposure path enumeration (Phase 6).

Enumerates risky paths through the exposure graph — from agent/delegation source nodes to sink nodes
(MCP tools, credentials, GitHub/CI scopes, changes) — with bounded depth. Each path is source-free:
node-category sequence, length/risk/status buckets, a path category, hashes, and reason codes only.
No names, URLs, repo names, paths, or secrets.
"""

from __future__ import annotations

from typing import cast

from codetrials.exposure.common import find_forbidden_keys, hash_obj
from codetrials.exposure.reasons import risk_rank, worst_bucket

SCHEMA_VERSION = "1.0"

_SOURCE_CATEGORIES = ("agent_identity", "delegation")
_SINK_CATEGORIES = (
    "mcp_tool", "credential_scope", "github_scope", "ci_scope", "agentic_change")

_DEPTH_LIMIT = {"shallow": 3, "medium": 5, "deep": 8, "unknown": 5}

# Worst path status: an unblocked path is the most exposed (nothing stops it).
_STATUS_RANK = {"blocked": 0, "gated": 1, "review_required": 2, "unblocked": 3, "unknown": 1}

_MAX_PATHS = 200

# Named exposure-path patterns keyed by an ordered category signature membership.
_NAMED_PATTERNS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("agent_to_mcp_tool_to_github_change", ("mcp_tool", "github_scope", "agentic_change")),
    ("agent_to_ci_write_to_change", ("ci_scope", "agentic_change")),
    ("delegation_to_overbroad_credential_to_tool", ("delegation", "credential_scope", "mcp_tool")),
    ("stale_authorization_to_mcp_network_tool", ("authorization_envelope", "mcp_tool")),
    ("untrusted_tool_to_change_without_proof", ("mcp_tool", "agentic_change")),
    ("missing_gateway_control_to_unblocked_change", ("agentic_change", "gateway_decision")),
    ("trust_gap_to_policy_bypass", ("trust_gap", "policy")),
)


def _index(graph: dict[str, object]) -> tuple[
        dict[str, dict[str, object]], dict[str, list[tuple[str, str, str]]]]:
    node_by_hash: dict[str, dict[str, object]] = {}
    for node in cast("list[object]", graph.get("nodes", [])):
        if isinstance(node, dict):
            n = cast("dict[str, object]", node)
            node_by_hash[str(n.get("node_hash"))] = n
    adjacency: dict[str, list[tuple[str, str, str]]] = {}
    for edge in cast("list[object]", graph.get("edges", [])):
        if isinstance(edge, dict):
            e = cast("dict[str, object]", edge)
            src = str(e.get("source_hash"))
            adjacency.setdefault(src, []).append((
                str(e.get("target_hash")), str(e.get("edge_category")),
                str(e.get("status_bucket", "unknown"))))
    return node_by_hash, adjacency


def _path_category(categories: list[str]) -> str:
    present = set(categories)
    for name, required in _NAMED_PATTERNS:
        if present.issuperset(required):
            return name
    return f"{categories[0]}_to_{categories[-1]}" if categories else "unknown"


def _length_bucket(length: int) -> str:
    if length <= 2:
        return "shallow"
    if length <= 4:
        return "medium"
    return "deep"


def _classify_path(
    node_categories: list[str], node_risks: list[str], statuses: list[str],
) -> dict[str, object]:
    worst_status = max(statuses, key=lambda s: _STATUS_RANK.get(s, 1)) if statuses else "unknown"
    node_risk = worst_bucket(tuple(node_risks), default="low")
    # An unblocked path escalates risk; a blocked path caps it.
    if worst_status == "blocked":
        path_risk = "low"
        path_status = "blocked"
    elif worst_status == "unblocked":
        path_risk = worst_bucket((node_risk, "high"), default="high")
        path_status = "unblocked"
    elif worst_status == "review_required":
        path_risk = node_risk
        path_status = "review_required"
    elif worst_status == "gated":
        path_risk = worst_bucket((node_risk,), default="low") if risk_rank(
            node_risk) >= 3 else "low"
        path_status = "gated"
    else:
        path_risk = node_risk
        path_status = "unknown"
    return {"risk_bucket": path_risk, "status_bucket": path_status}


def enumerate_paths(
    graph: object, *, max_depth_bucket: str = "medium",
) -> dict[str, object]:
    """Enumerate source-free exposure paths through the graph with bounded depth."""
    data = cast("dict[str, object]", graph) if isinstance(graph, dict) else {}
    node_by_hash, adjacency = _index(data)
    depth_limit = _DEPTH_LIMIT.get(max_depth_bucket, 5)
    if not node_by_hash:
        return _empty("EXPOSURE_PATHS_INSUFFICIENT_EVIDENCE")

    source_hashes = [
        h for h, n in node_by_hash.items()
        if str(n.get("node_category")) in _SOURCE_CATEGORIES]
    paths: list[dict[str, object]] = []
    seen_signatures: set[str] = set()

    def _dfs(current: str, visited: list[str], statuses: list[str]) -> None:
        if len(paths) >= _MAX_PATHS or len(visited) > depth_limit:
            return
        node = node_by_hash.get(current, {})
        category = str(node.get("node_category"))
        if len(visited) >= 2 and category in _SINK_CATEGORIES:
            categories = [str(node_by_hash[h].get("node_category")) for h in visited]
            risks = [str(node_by_hash[h].get("risk_bucket", "unknown")) for h in visited]
            signature = "->".join(visited)
            if signature not in seen_signatures:
                seen_signatures.add(signature)
                classification = _classify_path(categories, risks, statuses)
                path_category = _path_category(categories)
                path: dict[str, object] = {
                    "path_hash": hash_obj({"nodes": visited, "cats": categories}),
                    "path_category": path_category,
                    "node_category_sequence": categories,
                    "length_bucket": _length_bucket(len(visited)),
                    "reason_codes": ["EXPOSURE_PATHS_READY"],
                    **classification,
                }
                paths.append(path)
        for target, _edge_cat, status in adjacency.get(current, []):
            if target not in visited:
                _dfs(target, [*visited, target], [*statuses, status])

    for source in sorted(source_hashes):
        _dfs(source, [source], [])

    paths.sort(key=lambda p: (-risk_rank(str(p["risk_bucket"])), str(p["path_hash"])))
    paths = paths[:_MAX_PATHS]
    worst = worst_bucket(tuple(str(p["risk_bucket"]) for p in paths), default="low")
    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "exposure_graph_hash": str(data.get("exposure_graph_hash", "unknown")),
        "path_count": len(paths),
        "worst_path_risk_bucket": worst,
        "max_depth_bucket": max_depth_bucket,
        "paths": paths,
        "state": "exposure_low" if not paths else f"exposure_{_state_suffix(worst)}",
        "reason_code": "EXPOSURE_PATHS_READY" if paths else (
            "EXPOSURE_PATHS_INSUFFICIENT_EVIDENCE"),
    }
    result["artifact_hash"] = hash_obj(result)
    if find_forbidden_keys(result):
        result["reason_code"] = "EXPOSURE_PRIVACY_VIOLATION"
    return result


def _state_suffix(bucket: str) -> str:
    return bucket if bucket in ("low", "medium", "high", "critical") else "unknown"


def _empty(reason_code: str) -> dict[str, object]:
    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "exposure_graph_hash": "unknown",
        "path_count": 0,
        "worst_path_risk_bucket": "low",
        "max_depth_bucket": "medium",
        "paths": [],
        "state": "exposure_insufficient_evidence",
        "reason_code": reason_code,
    }
    result["artifact_hash"] = hash_obj(result)
    return result


def validate_paths(paths: object) -> dict[str, object]:
    if not isinstance(paths, dict):
        return {"valid": False, "forbidden": [],
                "reason_code": "EXPOSURE_PATHS_INSUFFICIENT_EVIDENCE"}
    data = cast("dict[str, object]", paths)
    forbidden = find_forbidden_keys(data)
    structural = isinstance(data.get("paths"), list)
    ok = structural and not forbidden
    return {
        "valid": ok,
        "forbidden": forbidden,
        "reason_code": (
            "EXPOSURE_PRIVACY_VIOLATION" if forbidden else (
                "EXPOSURE_PATHS_READY" if ok else "EXPOSURE_PATHS_INSUFFICIENT_EVIDENCE")),
    }


def explain_paths(paths: object) -> str:
    if not isinstance(paths, dict):
        return "Exposure paths: unknown."
    data = cast("dict[str, object]", paths)
    return (
        f"Exposure paths: {data.get('path_count', 0)} path(s), worst risk "
        f"{data.get('worst_path_risk_bucket', 'low')} at depth "
        f"{data.get('max_depth_bucket', 'medium')}. "
        "Node-category sequences and buckets only — no names, URLs, repo names, paths, or secrets."
    )
