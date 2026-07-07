# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 1: v2.5 integration map exists and documents reuse."""

from __future__ import annotations

from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]
_MAP = _REPO / "docs/engineering/v2.5-agent-detection-response-integration-map.md"


def test_integration_map_exists() -> None:
    assert _MAP.is_file()


def test_integration_map_documents_reuse() -> None:
    text = _MAP.read_text(encoding="utf-8")
    assert "not a greenfield build" in text
    assert "do NOT rebuild" in text
    assert "Detection and response for AI coding agents" in text


def test_integration_map_lists_pilot_path() -> None:
    text = _MAP.read_text(encoding="utf-8")
    assert "Minimum sellable ADR pilot path" in text
    assert "github-mcp-ci" in text


def test_integration_map_names_reused_modules() -> None:
    text = _MAP.read_text(encoding="utf-8")
    for module in (
        "gateway.common", "codetrials.gateway", "codetrials.redteam", "codetrials.enterprise",
    ):
        assert module in text
