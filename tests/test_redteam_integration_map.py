# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 1: v2.4 continuous agent red-team integration map."""

from __future__ import annotations

from pathlib import Path


def test_integration_map_exists_and_names_reuse() -> None:
    path = (Path(__file__).resolve().parents[1]
            / "docs/engineering/v2.4-continuous-agent-redteam-integration-map.md")
    text = path.read_text(encoding="utf-8")
    assert "not a greenfield build" in text.lower()
    assert "do NOT rebuild" in text
    assert "find_forbidden_keys" in text
    assert "safe_fixture_only" in text
    assert "evaluate_call" in text
    assert "skillchain" in text.lower()
    assert "workgraph" in text.lower()
    assert "pilot" in text.lower()
    assert "non-destructive" in text.lower()
