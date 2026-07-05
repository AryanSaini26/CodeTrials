# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 1: v2.3 enterprise integration map."""

from __future__ import annotations

from pathlib import Path


def test_integration_map_exists_and_names_reuse() -> None:
    path = (Path(__file__).resolve().parents[1]
            / "docs/engineering/v2.3-enterprise-agent-security-gateway-integration-map.md")
    text = path.read_text(encoding="utf-8")
    assert "not a greenfield build" in text.lower()
    assert "do NOT rebuild" in text
    assert "find_forbidden_keys" in text
    assert "evaluate_call" in text
    assert "gateway" in text.lower()
    assert "GitHub + MCP + CI" in text
    assert "pilot" in text.lower()
