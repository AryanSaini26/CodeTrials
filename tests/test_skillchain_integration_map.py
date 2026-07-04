# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 1: integration map."""

from __future__ import annotations

from pathlib import Path


def test_integration_map_exists_and_names_reuse() -> None:
    path = (Path(__file__).resolve().parents[1]
            / "docs/engineering/v2.1-verified-agent-skillchain-integration-map.md")
    text = path.read_text(encoding="utf-8")
    assert "do-not-rebuild" in text.lower() or "do NOT rebuild" in text
    assert "workgraph.playbook" in text
    assert "find_forbidden_keys" in text
