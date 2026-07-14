# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 5: exposure path enumeration."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.exposure.common import find_forbidden_keys
from codetrials.exposure.graph import build_from_fixture
from codetrials.exposure.paths import enumerate_paths, explain_paths, validate_paths

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "exposure"


def _graph() -> dict[str, object]:
    return build_from_fixture(
        json.loads((_FIX / "graphs" / "sample-graph.json").read_text(encoding="utf-8")))


def test_paths_enumerated_source_free() -> None:
    result = enumerate_paths(_graph())
    assert result["path_count"] > 0
    assert result["reason_code"] == "EXPOSURE_PATHS_READY"
    assert validate_paths(result)["valid"] is True
    assert find_forbidden_keys(result) == []


def test_paths_sorted_by_risk() -> None:
    from codetrials.exposure.reasons import risk_rank
    paths = enumerate_paths(_graph())["paths"]
    ranks = [risk_rank(p["risk_bucket"]) for p in paths]
    assert ranks == sorted(ranks, reverse=True)


def test_path_has_category_sequence_and_buckets() -> None:
    paths = enumerate_paths(_graph())["paths"]
    first = paths[0]
    assert isinstance(first["node_category_sequence"], list)
    assert first["length_bucket"] in ("shallow", "medium", "deep")
    assert first["status_bucket"] in ("blocked", "gated", "review_required", "unblocked", "unknown")
    assert first["path_category"]


def test_depth_bound_limits_paths() -> None:
    shallow = enumerate_paths(_graph(), max_depth_bucket="shallow")
    deep = enumerate_paths(_graph(), max_depth_bucket="deep")
    assert shallow["path_count"] <= deep["path_count"]


def test_empty_graph_insufficient() -> None:
    result = enumerate_paths({"nodes": [], "edges": []})
    assert result["path_count"] == 0
    assert result["reason_code"] == "EXPOSURE_PATHS_INSUFFICIENT_EVIDENCE"


def test_unblocked_path_is_risky() -> None:
    # A short unblocked agent->tool graph should classify as unblocked with elevated risk.
    graph = build_from_fixture({
        "nodes": [
            {"id": "a", "category": "agent_identity", "key": "a", "risk_bucket": "medium"},
            {"id": "e", "category": "authorization_envelope", "key": "e", "risk_bucket": "high"},
            {"id": "t", "category": "mcp_tool", "key": "t", "risk_bucket": "high"}],
        "edges": [
            {"category": "authorized_for", "source": "a", "target": "e",
             "status_bucket": "unblocked"},
            {"category": "can_use_tool", "source": "e", "target": "t",
             "status_bucket": "unblocked"}]})
    result = enumerate_paths(graph)
    assert any(p["status_bucket"] == "unblocked" for p in result["paths"])
    assert result["worst_path_risk_bucket"] in ("high", "critical")


def test_privacy_violation_flagged() -> None:
    result = enumerate_paths(_graph())
    tampered = {**result, "repo_name": "acme/app"}
    assert validate_paths(tampered)["reason_code"] == "EXPOSURE_PRIVACY_VIOLATION"


def test_explain_source_free() -> None:
    assert "node-category sequences" in explain_paths(enumerate_paths(_graph())).lower()


def test_paths_no_leak() -> None:
    blob = json.dumps(enumerate_paths(_graph()))
    for leak in ("agent-alpha", "tool-network", "cred-broad"):
        assert leak not in blob
