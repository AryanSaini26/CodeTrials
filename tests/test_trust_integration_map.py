# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 1: v2.6 integration map exists and documents reuse."""

from __future__ import annotations

from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]
_MAP = _REPO / "docs/engineering/v2.6-agent-trust-center-integration-map.md"


def test_integration_map_exists() -> None:
    assert _MAP.is_file()


def test_integration_map_documents_reuse() -> None:
    text = _MAP.read_text(encoding="utf-8")
    assert "not a greenfield build" in text
    assert "do NOT rebuild" in text
    assert "AI Coding Agent Governance Evidence" in text


def test_integration_map_no_compliance_claims() -> None:
    text = " ".join(_MAP.read_text(encoding="utf-8").lower().split())
    assert "never certification or compliance" in text
    assert "no legal advice" in text


def test_integration_map_lists_pilot_path() -> None:
    text = _MAP.read_text(encoding="utf-8")
    assert "Minimum sellable Trust Center pilot path" in text
    assert "iso-42001" in text
