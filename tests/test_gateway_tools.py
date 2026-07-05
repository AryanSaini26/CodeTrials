# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 4: tool + server registry."""

from __future__ import annotations

from codetrials.gateway.common import find_forbidden_keys
from codetrials.gateway.tools import register_server, register_tool, tool_from_dict
from tests.gateway_fixtures import GITHUB_TOOL, NETWORK_TOOL


def test_register_tool() -> None:
    tool = register_tool(GITHUB_TOOL)
    assert tool.tool_id.startswith("cttool_")
    assert tool.tool_category == "github"
    assert tool.auth_mode == "token"
    assert find_forbidden_keys(tool.to_dict()) == []
    assert tool_from_dict(tool.to_dict()).tool_id == tool.tool_id


def test_network_tool_high_risk() -> None:
    tool = register_tool(NETWORK_TOOL)
    assert tool.risk_bucket == "high"
    assert tool.signature_status == "missing"


def test_register_server() -> None:
    server = register_server({"name": "local", "server_category": "mcp", "auth_mode": "local",
                              "tools": ["a", "b"]})
    assert server.server_id.startswith("ctserver_")
    assert server.tool_count == 2
