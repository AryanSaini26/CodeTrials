# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 5: discovery and inventory."""

from __future__ import annotations

from codetrials.gateway.common import find_forbidden_keys
from codetrials.gateway.discovery import build_inventory, discover_servers, discover_tools


def test_discovery_and_inventory() -> None:
    tools = discover_tools({"tools": [
        {"name": "github-mcp", "tool_category": "github"},
        {"name": "mystery", "tool_category": "unknown"}]})
    servers = discover_servers({"servers": [{"name": "s", "server_category": "mcp"}]})
    inventory = build_inventory(tools, servers)
    assert inventory.tool_count == 2
    assert inventory.server_count == 1
    assert find_forbidden_keys(inventory.to_dict()) == []
