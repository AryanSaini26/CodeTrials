# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 4: exposure graph source adapters."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.exposure import adapters
from codetrials.exposure.common import find_forbidden_keys
from codetrials.exposure.graph import build_from_repo, validate_graph


def _write(root: Path, system: str, name: str, payload: object) -> None:
    latest = root / ".codetrials" / system / "latest"
    latest.mkdir(parents=True, exist_ok=True)
    (latest / name).write_text(json.dumps(payload) + "\n", encoding="utf-8")


def _seed(root: Path) -> None:
    _write(root, "identity", "agent-registry.json", {"agents": [
        {"agent_identity_hash": "h_agent", "credential_scope_bucket": "broad"}]})
    _write(root, "identity", "authorization-envelope.json", {
        "authorization_envelope_hash": "h_env", "agent_identity_hash": "h_agent",
        "credential_scope_bucket": "admin_like", "approval_status_bucket": "pending"})
    _write(root, "identity", "delegation-chain.json", {"delegations": [
        {"delegation_hash": "h_del", "delegate_agent_hash": "h_agent",
         "recursive_delegation_bucket": "high"}]})
    _write(root, "identity", "identity-authorization-proof.json", {"artifact_hash": "h_proof"})
    _write(root, "mcp_trust", "mcp-bom.json", {
        "server_hash": "h_server", "permission_risk_bucket": "high",
        "tool_hashes": ["h_tool1", "h_tool2"]})
    _write(root, "change", "change-record.json", {"change_hash": "h_change"})
    _write(root, "change", "change-policy-decision.json", {"confidence_bucket": "medium"})
    _write(root, "adr", "adr-detection.json", {"adr_detection_bucket": "low",
                                               "artifact_hash": "h_adr"})
    _write(root, "trust", "trust-gaps.json", {"trust_gap_bucket": "medium",
                                              "artifact_hash": "h_trust"})
    _write(root, "gateway", "gateway-decision.json", {"gateway_decision_bucket": "low",
                                                      "artifact_hash": "h_gw"})


def test_identity_adapter_produces_nodes(tmp_path: Path) -> None:
    _seed(tmp_path)
    nodes, edges = adapters.adapt_identity(tmp_path)
    cats = {n["node_category"] for n in nodes}
    assert "agent_identity" in cats
    assert "authorization_envelope" in cats
    assert "credential_scope" in cats
    assert "delegation" in cats
    assert "proof" in cats
    assert any(e["edge_category"] == "delegated_to" for e in edges)
    assert find_forbidden_keys(nodes) == []


def test_mcp_trust_adapter(tmp_path: Path) -> None:
    _seed(tmp_path)
    nodes, edges = adapters.adapt_mcp_trust(tmp_path)
    cats = {n["node_category"] for n in nodes}
    assert "mcp_server" in cats
    assert "mcp_tool" in cats
    assert any(e["edge_category"] == "can_access_mcp" for e in edges)


def test_missing_artifacts_are_advisory(tmp_path: Path) -> None:
    # No .codetrials seeded → every adapter returns empty.
    for adapter in adapters.ADAPTERS.values():
        nodes, edges = adapter(tmp_path)
        assert nodes == [] and edges == []


def test_malformed_artifact_handled(tmp_path: Path) -> None:
    latest = tmp_path / ".codetrials" / "identity" / "latest"
    latest.mkdir(parents=True, exist_ok=True)
    (latest / "agent-registry.json").write_text("{not json", encoding="utf-8")
    nodes, edges = adapters.adapt_identity(tmp_path)
    assert nodes == [] and edges == []


def test_collect_builds_source_free_graph(tmp_path: Path) -> None:
    _seed(tmp_path)
    graph = build_from_repo(tmp_path)
    assert graph["node_count"] > 0
    assert graph["reason_code"] == "EXPOSURE_GRAPH_READY"
    assert validate_graph(graph)["valid"] is True
    assert find_forbidden_keys(graph) == []
    blob = json.dumps(graph)
    for leak in ("h_agent", "h_server", "h_tool1"):
        assert leak not in blob  # upstream hashes are re-hashed, not copied
    assert set(graph["sources"]) >= {"identity", "mcp_trust", "change"}


def test_collect_respects_source_filter(tmp_path: Path) -> None:
    _seed(tmp_path)
    nodes, _edges, used = adapters.collect(tmp_path, sources=["identity"])
    assert used == ["identity"]
    assert all(n["node_category"] != "mcp_server" for n in nodes)


def test_collect_ignores_unknown_source(tmp_path: Path) -> None:
    _seed(tmp_path)
    _nodes, _edges, used = adapters.collect(tmp_path, sources=["identity", "nonsense"])
    assert "nonsense" not in used
