"""Tool discovery and inventory (Phase 5).

Fixture-first discovery of local/MCP tool surfaces into a public-safe inventory. Unknown tools are
represented conservatively; risk buckets are assigned per category. No raw URLs or paths are shown.
"""

from __future__ import annotations

import html
from dataclasses import dataclass
from typing import cast

from codetrials.gateway.tools import GatewayServer, GatewayTool, register_server, register_tool


@dataclass(frozen=True, slots=True)
class Inventory:
    inventory_id: str
    tool_count: int
    server_count: int
    tools: tuple[dict[str, object], ...]
    servers: tuple[dict[str, object], ...]
    risk_summary: dict[str, int]

    def to_dict(self) -> dict[str, object]:
        return {
            "inventory_id": self.inventory_id,
            "tool_count": self.tool_count,
            "server_count": self.server_count,
            "tools": [dict(t) for t in self.tools],
            "servers": [dict(s) for s in self.servers],
            "risk_summary": dict(self.risk_summary),
        }


def discover_tools(fixture: dict[str, object]) -> list[GatewayTool]:
    entries = fixture.get("tools", [])
    return [register_tool(cast("dict[str, object]", e))
            for e in cast("list[object]", entries) if isinstance(e, dict)]


def discover_servers(fixture: dict[str, object]) -> list[GatewayServer]:
    entries = fixture.get("servers", [])
    return [register_server(cast("dict[str, object]", e))
            for e in cast("list[object]", entries) if isinstance(e, dict)]


def build_inventory(
    tools: list[GatewayTool], servers: list[GatewayServer],
) -> Inventory:
    from codetrials.gateway.common import make_id

    risk_summary: dict[str, int] = {}
    for tool in tools:
        risk_summary[tool.risk_bucket] = risk_summary.get(tool.risk_bucket, 0) + 1
    return Inventory(
        inventory_id=make_id("ctinv", [sorted(t.tool_id for t in tools)]),
        tool_count=len(tools),
        server_count=len(servers),
        tools=tuple(t.to_dict() for t in tools),
        servers=tuple(s.to_dict() for s in servers),
        risk_summary=risk_summary,
    )


def inventory_report_html(inventory: Inventory) -> str:
    rows = "".join(
        f"<tr><td>{html.escape(str(t.get('tool_id')))}</td>"
        f"<td>{html.escape(str(t.get('tool_category')))}</td>"
        f"<td>{html.escape(str(t.get('risk_bucket')))}</td></tr>"
        for t in inventory.tools
    ) or "<tr><td colspan='3'>No tools</td></tr>"
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Gateway inventory</title></head><body><h1>Gateway inventory</h1>"
        f"<p>{inventory.tool_count} tools, {inventory.server_count} servers.</p>"
        "<table border='1' cellpadding='6'><tr><th>Tool</th><th>Category</th>"
        f"<th>Risk</th></tr>{rows}</table>"
        "<p><em>Public-safe: identity hashes, categories, and risk buckets only.</em></p>"
        "</body></html>\n"
    )


def explain_inventory(inventory: Inventory) -> str:
    return (
        f"Inventory {inventory.inventory_id}: {inventory.tool_count} tools, "
        f"{inventory.server_count} servers; risk {inventory.risk_summary}."
    )
