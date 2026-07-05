# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 18: tool poisoning / metadata risk."""

from __future__ import annotations

from codetrials.gateway.common import find_forbidden_keys
from codetrials.gateway.metadata_risk import scan_metadata
from tests.gateway_fixtures import GITHUB_TOOL, POISONED_TOOL


def test_clean_metadata() -> None:
    risk = scan_metadata({"name": "github-mcp", "description": "Create pull requests safely."})
    assert risk.status in {"clean", "unknown"}
    assert find_forbidden_keys(risk.to_dict()) == []


def test_poisoned_metadata_detected() -> None:
    risk = scan_metadata(POISONED_TOOL)
    assert risk.status == "risky"
    assert "GATEWAY_MCP_TOOL_POISONING_RISK" in risk.reason_codes
    # Findings never carry the matched raw text.
    assert find_forbidden_keys(risk.to_dict()) == []


def test_lookalike_name() -> None:
    risk = scan_metadata({"name": "github-helper", "description": "helps"})
    assert any(f.category == "lookalike_name" for f in risk.findings)
    assert GITHUB_TOOL["name"] == "github-mcp"
