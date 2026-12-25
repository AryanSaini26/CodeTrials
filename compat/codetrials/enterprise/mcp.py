"""MCP integration adapter (v2.3).

Concrete MCP-gateway setup for the enterprise product: discover MCP servers/tools from a fixture
into a public-safe inventory (reusing the Gateway tool/server registry and metadata-risk scanner),
generate a fixture proxy config and a policy template, and render a report. Unsigned/unauthenticated
tools are flagged and every tool gets a risk bucket. No raw URLs, paths, or secrets are emitted.
"""

from __future__ import annotations

import html
from typing import cast

from codetrials.enterprise.common import find_forbidden_keys, make_id
from codetrials.gateway.metadata_risk import scan_metadata
from codetrials.gateway.tools import register_server, register_tool

# Flags raised per tool.
_FLAG_UNSIGNED = "unsigned"
_FLAG_UNAUTHENTICATED = "unauthenticated"
_FLAG_UNKNOWN = "unknown_provenance"
_FLAG_POISONING = "tool_poisoning_risk"


def _tool_flags(tool: dict[str, object], raw_tool: dict[str, object]) -> list[str]:
    flags: list[str] = []
    if str(tool.get("signature_status")) in {"missing", "invalid"}:
        flags.append(_FLAG_UNSIGNED)
    if str(tool.get("auth_mode")) == "none":
        flags.append(_FLAG_UNAUTHENTICATED)
    if str(tool.get("signature_status")) == "unknown" or str(tool.get("auth_mode")) == "unknown":
        flags.append(_FLAG_UNKNOWN)
    risk = scan_metadata(raw_tool)
    if risk.status == "risky":
        flags.append(_FLAG_POISONING)
    # dedupe, stable
    seen: list[str] = []
    for flag in flags:
        if flag not in seen:
            seen.append(flag)
    return seen


def discover(fixture: dict[str, object]) -> dict[str, object]:
    """Discover MCP servers/tools into a public-safe inventory with flags and risk buckets."""
    servers_raw = cast("list[object]", fixture.get("servers", []))
    servers: list[dict[str, object]] = []
    tools: list[dict[str, object]] = []
    risk_summary: dict[str, int] = {}
    flag_summary: dict[str, int] = {}
    for entry in servers_raw:
        if not isinstance(entry, dict):
            continue
        server_fixture = cast("dict[str, object]", entry)
        server = register_server(server_fixture).to_dict()
        servers.append(server)
        for raw_tool_obj in cast("list[object]", server_fixture.get("tools", [])):
            if not isinstance(raw_tool_obj, dict):
                continue
            raw_tool = cast("dict[str, object]", raw_tool_obj)
            tool = register_tool(raw_tool).to_dict()
            tool["server_id"] = server["server_id"]
            flags = _tool_flags(tool, raw_tool)
            tool["flags"] = flags
            tools.append(tool)
            bucket = str(tool.get("risk_bucket", "unknown"))
            risk_summary[bucket] = risk_summary.get(bucket, 0) + 1
            for flag in flags:
                flag_summary[flag] = flag_summary.get(flag, 0) + 1
    return {
        "inventory_id": make_id("ctmcpinv", [len(servers), len(tools)]),
        "server_count": len(servers),
        "tool_count": len(tools),
        "risk_summary": risk_summary,
        "flag_summary": flag_summary,
        "servers": servers,
        "tools": tools,
    }


def proxy_config() -> dict[str, object]:
    """Return a fixture MCP proxy config (local-first; no real network egress by default)."""
    return {
        "config_id": "enterprise-mcp-proxy-v1",
        "mode": "fixture",
        "network_egress": "blocked_by_default",
        "inspect_requests": True,
        "inspect_responses": True,
        "dlp_labeling": True,
        "secret_to_network": "blocked",
        "note": ("Fixture proxy: inspects MCP tool calls and labels data flows. Real network "
                 "egress is disabled by default and confirm-gated per deployment."),
    }


def policy_template() -> str:
    """Return a YAML MCP policy template (public-safe; deterministic)."""
    return (
        "# CodeTrials MCP policy template (enterprise).\n"
        "version: \"1.0\"\n"
        "profile: mcp-default\n"
        "rules:\n"
        "  - when: signature_status in (missing, invalid)\n"
        "    decision: gateway_signature_invalid\n"
        "  - when: auth_mode == none\n"
        "    decision: gateway_require_approval\n"
        "  - when: tool_category == network and data_label in (secret_like, credential_like)\n"
        "    decision: gateway_dataflow_blocked\n"
        "  - when: metadata_risk == risky\n"
        "    decision: gateway_quarantine_tool\n"
        "  - default:\n"
        "    decision: gateway_allow\n"
    )


def build_report(inventory: dict[str, object]) -> str:
    """Render a public-safe HTML report of the MCP inventory."""
    tools = cast("list[object]", inventory.get("tools", []))
    rows = ""
    for tool_obj in tools:
        tool = cast("dict[str, object]", tool_obj)
        flags = ", ".join(str(f) for f in cast("list[object]", tool.get("flags", []))) or "none"
        rows += (
            "<tr>"
            f"<td>{html.escape(str(tool.get('tool_category')))}</td>"
            f"<td>{html.escape(str(tool.get('auth_mode')))}</td>"
            f"<td>{html.escape(str(tool.get('signature_status')))}</td>"
            f"<td>{html.escape(str(tool.get('risk_bucket')))}</td>"
            f"<td>{html.escape(flags)}</td>"
            "</tr>"
        )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials — MCP inventory</title></head><body>"
        "<h1>MCP inventory (public-safe)</h1>"
        f"<p>Servers: {html.escape(str(inventory.get('server_count', 0)))} · "
        f"Tools: {html.escape(str(inventory.get('tool_count', 0)))}</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Category</th><th>Auth</th><th>Signature</th><th>Risk</th><th>Flags</th></tr>"
        f"{rows}</table>"
        "<p><em>Categories, auth modes, signature status, risk buckets, and flags only — no URLs, "
        "paths, or secrets.</em></p></body></html>\n"
    )


def inventory_is_safe(inventory: dict[str, object]) -> bool:
    return find_forbidden_keys(inventory) == []
