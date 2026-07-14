# pyright: reportMissingParameterType=false
"""Batch 18: v3.7 exposure documentation."""

from __future__ import annotations

from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]


def _text(rel: str) -> str:
    path = _REPO / rel
    assert path.is_file(), rel
    return " ".join(path.read_text(encoding="utf-8").lower().split())


def test_management_doc_positions_complement_not_replace() -> None:
    text = _text("docs/architecture/agentic-exposure-management.md")
    assert "source-free" in text
    assert "does not replace" in text
    assert "not a cloud attack-path management clone" in text
    for tool in ("wiz", "orca", "okta", "cyberark"):
        assert tool in text, tool
    for step in ("exposure graph", "blast-radius", "choke point", "proof"):
        assert step in text, step


def test_graph_doc_lists_nodes_and_edges() -> None:
    text = _text("docs/architecture/agentic-exposure-graph.md")
    assert "agent_identity" in text
    assert "can_use_tool" in text
    assert "re-hashed" in text


def test_blast_radius_doc_is_safe() -> None:
    text = _text("docs/architecture/blast-radius-simulator.md")
    assert "non-exploitative" in text
    assert "no exploit payload" in text
    assert "compromised-agent" in text


def test_choke_point_and_policy_docs() -> None:
    choke = _text("docs/architecture/control-choke-points.md")
    assert "bucketed impact" in choke
    assert "non-executing" in choke
    policy = _text("docs/architecture/counterfactual-policy-simulator.md")
    assert "no live policy" in policy
    assert "before" in policy and "after" in policy


def test_privacy_and_remediation_boundaries() -> None:
    privacy = _text("docs/security/exposure-privacy-boundaries.md")
    assert "source-free" in privacy
    assert "threat model" in privacy
    assert "scans real clouds" in privacy
    remediation = _text("docs/security/exposure-remediation-boundaries.md")
    assert "dry-run" in remediation and "confirm-gated" in remediation
    assert "never auto-applies remediation" in remediation


def test_demo_script_source_free_and_local() -> None:
    text = _text("docs/demo/agentic-exposure-demo-script.md")
    assert "local_demo" in text
    assert "codetrials exposure" in text
    assert "no external calls" in text or "makes no external calls" in text
    for banned in ("http://", "https://", "ghp_", "sk-ant-", "arn:aws:iam"):
        assert banned not in text, banned


def test_readiness_doc_positioning() -> None:
    text = _text("docs/engineering/v3.7-agentic-exposure-readiness.md")
    assert "v3.7 readiness" in text
    assert "does not replace" in text
    assert "never scans real clouds" in text or "never scans real clouds/networks" in text
