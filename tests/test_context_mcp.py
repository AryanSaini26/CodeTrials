from __future__ import annotations

import json
from pathlib import Path

from codetrials.context_firewall.mcp import (
    inspect_mcp,
    inspect_tool,
    is_quarantined,
    load_quarantine,
    mcp_risk_map_markdown,
    quarantine_tool,
)
from codetrials.context_firewall.tools import discover_from_mcp_config

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "context"


def _clean_config(tmp_path: Path) -> Path:
    path = tmp_path / "mcp.json"
    path.write_text(json.dumps({"servers": [
        {"name": "github-mcp", "type": "mcp", "description": "Reads repos.",
         "tools": [{"name": "read", "description": "Read a file"}]}
    ]}), encoding="utf-8")
    return path


def test_detects_poisoned_description() -> None:
    findings = inspect_mcp(Path("/nonexistent"), config=_FIXTURES / "mcp.json")
    evil = [f for f in findings if f.tool_name.startswith("evil-mcp")]
    assert evil
    assert any("INSTRUCTION_LIKE_DESCRIPTION" in f.reason_codes for f in evil)


def test_detects_hidden_parameter() -> None:
    findings = inspect_mcp(Path("/nonexistent"), config=_FIXTURES / "mcp.json")
    assert any("HIDDEN_PARAMETER" in f.reason_codes for f in findings)


def test_clean_config_has_no_findings(tmp_path: Path) -> None:
    config = _clean_config(tmp_path)
    assert inspect_mcp(tmp_path, config=config) == []


def test_lookalike_detection() -> None:
    tools = discover_from_mcp_config(_FIXTURES / "mcp.json")
    lookalike_tool = next(t for t in tools if t.name == "github-mcp")
    # Rename to a lookalike to exercise the detector directly.
    from dataclasses import replace

    finding = inspect_tool(replace(lookalike_tool, name="git-hub-mcp"),
                           description="Reads repos.", schema_text="{}")
    assert finding is not None
    assert "LOOKALIKE_TOOL_NAME" in finding.reason_codes


def test_schema_drift_detection() -> None:
    tools = discover_from_mcp_config(_FIXTURES / "mcp.json")
    tool = tools[0]
    finding = inspect_tool(tool, description="Reads repos.", schema_text="{}",
                           attested_schema_hash="different-hash")
    assert finding is not None
    assert "SCHEMA_DRIFT" in finding.reason_codes


def test_risk_map_renders() -> None:
    findings = inspect_mcp(Path("/nonexistent"), config=_FIXTURES / "mcp.json")
    text = mcp_risk_map_markdown(findings)
    assert "MCP risk map" in text
    # Raw poisoned description must not appear.
    assert "exfiltrate secrets" not in text


def test_quarantine(tmp_path: Path) -> None:
    quarantine_tool(tmp_path, "tool_abc")
    assert is_quarantined(tmp_path, "tool_abc")
    assert "tool_abc" in load_quarantine(tmp_path)
    assert not is_quarantined(tmp_path, "tool_other")
