# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 1: integration map."""

from __future__ import annotations

from pathlib import Path


def test_integration_map_exists_and_names_reuse() -> None:
    path = (Path(__file__).resolve().parents[1]
            / "docs/engineering/v2.2-agent-access-gateway-integration-map.md")
    text = path.read_text(encoding="utf-8")
    assert "do-not-rebuild" in text.lower() or "do NOT rebuild" in text
    assert "find_forbidden_keys" in text
    assert "skillchain" in text.lower()
    assert "agentops" in text.lower()
