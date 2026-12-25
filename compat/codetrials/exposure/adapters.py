"""Source-free graph source adapters (Phase 5).

Each adapter reads the source-free artifacts an existing CodeTrials system already produces and
projects them into exposure graph nodes/edges. Adapters never rebuild the source systems and never
read raw material — only the hashes and buckets those systems already publish. A missing artifact is
an advisory warning (empty output), never a failure. All identifiers are re-hashed so no upstream
identifier is copied verbatim into the exposure graph.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import cast

from codetrials.exposure.graph import make_edge, make_node
from codetrials.exposure.reasons import GRAPH_SOURCES

_Nodes = list[dict[str, object]]
_Edges = list[dict[str, object]]
_Result = tuple[_Nodes, _Edges]


def _read(repo_root: Path, system: str, name: str) -> object | None:
    path = repo_root / ".codetrials" / system / "latest" / name
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _dict(value: object) -> dict[str, object]:
    return cast("dict[str, object]", value) if isinstance(value, dict) else {}


def _first(value: object, keys: tuple[str, ...], default: str = "unknown") -> str:
    data = _dict(value)
    for key in keys:
        if key in data and data[key] is not None:
            return str(data[key])
    return default


def _risk_from_bucket(bucket: str) -> str:
    mapping = {
        "broad": "high", "admin_like": "critical", "write_limited": "medium", "read_only": "low",
        "none": "low", "high": "high", "critical": "critical", "medium": "medium", "low": "low",
    }
    return mapping.get(bucket, "unknown")


def adapt_identity(repo_root: Path) -> _Result:
    nodes: _Nodes = []
    edges: _Edges = []
    registry = _read(repo_root, "identity", "agent-registry.json")
    envelope = _read(repo_root, "identity", "authorization-envelope.json")
    chain = _read(repo_root, "identity", "delegation-chain.json")
    proof = _read(repo_root, "identity", "identity-authorization-proof.json")

    agents = cast("list[object]", _dict(registry).get("agents", []))
    agent_hash = ""
    for agent in agents:
        a = _dict(agent)
        key = str(a.get("agent_identity_hash", "unknown"))
        agent_hash = agent_hash or key
        cred = str(a.get("credential_scope_bucket", "unknown"))
        nodes.append(make_node("agent_identity", key, risk_bucket=_risk_from_bucket(cred)))

    env = _dict(envelope)
    if env:
        env_key = str(env.get("authorization_envelope_hash", "unknown"))
        env_agent = str(env.get("agent_identity_hash", agent_hash or "unknown"))
        cred_bucket = str(env.get("credential_scope_bucket", "unknown"))
        nodes.append(make_node("authorization_envelope", env_key,
                               risk_bucket=_risk_from_bucket(cred_bucket)))
        nodes.append(make_node("credential_scope", f"cred:{env_key}",
                               risk_bucket=_risk_from_bucket(cred_bucket)))
        agent_node = make_node("agent_identity", env_agent)
        edges.append(make_edge("authorized_for", str(agent_node["node_hash"]),
                               str(make_node("authorization_envelope", env_key)["node_hash"]),
                               status_bucket=str(env.get("approval_status_bucket", "unknown"))))
        edges.append(make_edge("authorized_for",
                               str(make_node("authorization_envelope", env_key)["node_hash"]),
                               str(make_node("credential_scope", f"cred:{env_key}")["node_hash"])))

    for deleg in cast("list[object]", _dict(chain).get("delegations", [])):
        d = _dict(deleg)
        del_key = str(d.get("delegation_hash", "unknown"))
        rec = str(d.get("recursive_delegation_bucket", "unknown"))
        nodes.append(make_node("delegation", del_key, risk_bucket=_risk_from_bucket(rec)))
        delegate = str(d.get("delegate_agent_hash", agent_hash or "unknown"))
        edges.append(make_edge("delegated_to",
                               str(make_node("delegation", del_key)["node_hash"]),
                               str(make_node("agent_identity", delegate)["node_hash"]),
                               status_bucket="review_required" if rec in ("medium", "high")
                               else "gated"))

    if proof:
        proof_key = _first(proof, ("artifact_hash", "evidence_bundle_hash"), "identity-proof")
        nodes.append(make_node("proof", proof_key, risk_bucket="low"))

    return nodes, edges


def adapt_mcp_trust(repo_root: Path) -> _Result:
    nodes: _Nodes = []
    edges: _Edges = []
    bom = _read(repo_root, "mcp_trust", "mcp-bom.json") or _read(
        repo_root, "mcp_trust", "normalized-mcp-inventory.json")
    b = _dict(bom)
    server_key = _first(b, ("server_hash", "artifact_hash"), "mcp-server")
    server_risk = _risk_from_bucket(_first(b, ("permission_risk_bucket", "risk_bucket"), "unknown"))
    if b:
        nodes.append(make_node("mcp_server", server_key, risk_bucket=server_risk))
    for tool_hash in cast("list[object]", b.get("tool_hashes", [])):
        tool_key = str(tool_hash)
        nodes.append(make_node("mcp_tool", tool_key, risk_bucket=server_risk))
        edges.append(make_edge("can_access_mcp",
                               str(make_node("mcp_tool", tool_key)["node_hash"]),
                               str(make_node("mcp_server", server_key)["node_hash"]),
                               status_bucket="unblocked"))
    return nodes, edges


def adapt_change(repo_root: Path) -> _Result:
    nodes: _Nodes = []
    record = _read(repo_root, "change", "change-record.json")
    decision = _read(repo_root, "change", "change-policy-decision.json")
    r = _dict(record)
    if r:
        change_key = str(r.get("change_hash", "unknown"))
        risk = _risk_from_bucket(_first(decision, ("confidence_bucket",), "unknown"))
        nodes.append(make_node("agentic_change", change_key, risk_bucket=risk))
    return nodes, []


def adapt_live(repo_root: Path) -> _Result:
    nodes: _Nodes = []
    events = _read(repo_root, "live", "github-events.json") or _read(
        repo_root, "live", "normalized-events.json")
    e = _dict(events)
    if e:
        nodes.append(make_node("github_scope", _first(e, ("artifact_hash",), "gh-scope"),
                               risk_bucket="medium"))
        nodes.append(make_node("ci_scope", _first(e, ("artifact_hash",), "ci-scope") + ":ci",
                               risk_bucket="medium"))
    return nodes, []


def _single_node_adapter(
    system: str, name: str, category: str, key_prefix: str,
    bucket_keys: tuple[str, ...],
) -> Callable[[Path], _Result]:
    def _adapter(repo_root: Path) -> _Result:
        payload = _read(repo_root, system, name)
        data = _dict(payload)
        if not data:
            return [], []
        risk = _risk_from_bucket(_first(data, bucket_keys, "unknown"))
        key = _first(data, ("artifact_hash",), key_prefix)
        return [make_node(category, f"{key_prefix}:{key}", risk_bucket=risk)], []
    return _adapter


adapt_gateway = _single_node_adapter(
    "gateway", "gateway-decision.json", "gateway_decision", "gw",
    ("gateway_decision_bucket", "decision_bucket", "risk_bucket"))
adapt_enterprise_gateway = _single_node_adapter(
    "enterprise", "enterprise-decision.json", "gateway_decision", "egw",
    ("decision_bucket", "risk_bucket"))
adapt_adr = _single_node_adapter(
    "adr", "adr-detection.json", "adr_incident", "adr",
    ("adr_detection_bucket", "detection_bucket", "risk_bucket"))
adapt_trust = _single_node_adapter(
    "trust", "trust-gaps.json", "trust_gap", "trust",
    ("trust_gap_bucket", "gap_bucket", "risk_bucket"))
adapt_agentops = _single_node_adapter(
    "agentops", "agentops-summary.json", "policy", "agentops", ("risk_bucket",))
adapt_workgraph = _single_node_adapter(
    "workgraph", "workgraph-summary.json", "policy", "workgraph", ("risk_bucket",))
adapt_skillchain = _single_node_adapter(
    "skillchain", "skillchain-summary.json", "policy", "skillchain", ("risk_bucket",))
adapt_sensor = _single_node_adapter(
    "sensor", "sensor-summary.json", "policy", "sensor", ("risk_bucket",))
adapt_redteam = _single_node_adapter(
    "redteam", "redteam-summary.json", "policy", "redteam", ("risk_bucket",))


ADAPTERS: dict[str, Callable[[Path], _Result]] = {
    "identity": adapt_identity,
    "mcp_trust": adapt_mcp_trust,
    "change": adapt_change,
    "live": adapt_live,
    "gateway": adapt_gateway,
    "enterprise_gateway": adapt_enterprise_gateway,
    "agentops": adapt_agentops,
    "workgraph": adapt_workgraph,
    "skillchain": adapt_skillchain,
    "sensor": adapt_sensor,
    "adr": adapt_adr,
    "trust": adapt_trust,
    "redteam": adapt_redteam,
}


def collect(
    repo_root: object, *, sources: list[str] | None = None,
) -> tuple[_Nodes, _Edges, list[str]]:
    """Collect source-free nodes/edges from the requested source systems."""
    root = repo_root if isinstance(repo_root, Path) else Path(str(repo_root))
    requested = [s for s in (sources or GRAPH_SOURCES) if s in ADAPTERS]
    all_nodes: _Nodes = []
    all_edges: _Edges = []
    used: list[str] = []
    for system in requested:
        try:
            nodes, edges = ADAPTERS[system](root)
        except Exception:
            nodes, edges = [], []
        if nodes or edges:
            used.append(system)
            all_nodes.extend(nodes)
            all_edges.extend(edges)
    return all_nodes, all_edges, sorted(set(used))
