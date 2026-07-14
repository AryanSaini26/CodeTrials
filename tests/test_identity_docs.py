# pyright: reportMissingParameterType=false
"""Batch 16: v3.6 identity documentation."""

from __future__ import annotations

from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]


def _text(rel: str) -> str:
    path = _REPO / rel
    assert path.is_file(), rel
    return " ".join(path.read_text(encoding="utf-8").lower().split())


def test_architecture_doc_positions_complement_not_replace() -> None:
    text = _text("docs/architecture/agent-identity-fabric.md")
    assert "source-free authorization evidence" in text
    assert "does not replace" in text
    for tool in ("okta", "microsoft entra", "hashicorp vault", "delinea", "cyberark"):
        assert tool in text, tool
    assert "not an iam" in text or "not iam" in text
    for step in ("authorization envelope", "delegation chain", "policy engine", "proof"):
        assert step in text, step


def test_privacy_boundaries_doc_states_invariants() -> None:
    text = _text("docs/security/agent-identity-privacy-boundaries.md")
    assert "source-free" in text
    assert "dry-run" in text and "confirm-gated" in text
    assert "never grant" in text or "never grants" in text
    assert "allow_live_access_changes" in text
    assert "threat model" in text


def test_demo_script_is_source_free_and_local() -> None:
    text = _text("docs/demo/agent-identity-demo-script.md")
    assert "local_demo" in text
    assert "codetrials identity" in text
    assert "no external calls" in text or "makes no external calls" in text
    for banned in ("http://", "https://", "ghp_", "sk-ant-"):
        assert banned not in text, banned
