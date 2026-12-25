"""Tool and MCP inventory: discover, hash, and risk-classify agent tools.

Discovers tools from the existing Runtime tool gateway config and from MCP config
fixtures, infers capabilities from names/descriptions/schemas, hashes the schema and
description, and assigns a coarse risk bucket. Tools default to ``unverified`` /
``unknown`` until a signed attestation exists (see ``tool_attestation``).
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import cast

TOOL_TYPES = ("mcp", "cli", "http", "json_rpc", "shell", "internal")
TRUST_STATUSES = ("trusted", "verified", "unverified", "blocked", "unknown")

# Capability keyword signals (matched against name + description + schema text).
_CAPABILITY_SIGNALS: dict[str, tuple[str, ...]] = {
    "read_repo": ("read", "repo", "file", "cat", "list"),
    "write_file": ("write", "edit", "create", "patch", "commit"),
    "open_pr": ("pull request", "open pr", "pr", "merge"),
    "network_request": ("http", "fetch", "curl", "request", "url", "network"),
    "read_secret": ("secret", "token", "env", "credential", "key"),
    "run_shell": ("shell", "exec", "command", "bash", "run"),
}
_HIGH_RISK_CAPS = frozenset({"network_request", "read_secret", "run_shell", "write_file"})


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class ToolRecord:
    tool_id: str
    name: str
    type: str
    trust_status: str
    capabilities: tuple[str, ...]
    schema_hash: str
    description_hash: str
    attestation_hash: str | None
    risk_score_bucket: str
    metadata: dict[str, str] = field(default_factory=lambda: cast("dict[str, str]", {}))

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def infer_capabilities(*, name: str, description: str, schema_text: str) -> tuple[str, ...]:
    haystack = f"{name}\n{description}\n{schema_text}".lower()
    caps = [cap for cap, signals in _CAPABILITY_SIGNALS.items()
            if any(signal in haystack for signal in signals)]
    return tuple(sorted(caps))


def risk_bucket(capabilities: tuple[str, ...], trust_status: str) -> str:
    high = len(set(capabilities) & _HIGH_RISK_CAPS)
    if trust_status == "blocked":
        return "critical"
    if high >= 3 or (high >= 1 and trust_status in {"unverified", "unknown"}):
        return "high" if high >= 2 else "medium"
    if high >= 1:
        return "medium"
    return "low"


def _make_tool(
    *, name: str, tool_type: str, description: str, schema: dict[str, object],
    trust_status: str = "unverified",
) -> ToolRecord:
    schema_text = json.dumps(schema, sort_keys=True)
    capabilities = infer_capabilities(name=name, description=description, schema_text=schema_text)
    status = trust_status if tool_type == "mcp" else (
        "unknown" if trust_status == "unverified" else trust_status
    )
    return ToolRecord(
        tool_id=f"tool_{_sha(name)[:10]}", name=name, type=tool_type, trust_status=status,
        capabilities=capabilities, schema_hash=_sha(schema_text),
        description_hash=_sha(description), attestation_hash=None,
        risk_score_bucket=risk_bucket(capabilities, status),
        metadata={"tool_category": tool_type},
    )


def discover_from_mcp_config(path: Path) -> list[ToolRecord]:
    """Discover MCP tools from a config fixture.

    Supports ``{"servers": [{"name", "type", "description", "tools": [...]}]}`` and
    ``{"mcpServers": {name: {"description", "tools": [...]}}}``.
    """
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    tools: list[ToolRecord] = []
    servers: list[dict[str, object]] = []
    if isinstance(raw.get("servers"), list):
        servers = cast("list[dict[str, object]]", raw["servers"])
    elif isinstance(raw.get("mcpServers"), dict):
        for name, cfg in cast("dict[str, object]", raw["mcpServers"]).items():
            entry = cast("dict[str, object]", cfg)
            entry["name"] = name
            servers.append(entry)
    for server in servers:
        name = str(server.get("name", "unknown"))
        description = str(server.get("description", ""))
        tools.append(_make_tool(
            name=name, tool_type="mcp", description=description, schema=server,
        ))
        for tool in cast("list[dict[str, object]]", server.get("tools", [])):
            tool_name = f"{name}.{tool.get('name', 'tool')}"
            tools.append(_make_tool(
                name=tool_name, tool_type="mcp", description=str(tool.get("description", "")),
                schema=tool,
            ))
    return tools


def discover_from_gateway(repo_root: Path, config_path: Path | None = None) -> list[ToolRecord]:
    """Discover CLI/HTTP/JSON-RPC tools from the Runtime tool gateway config."""
    from codetrials.runtime.tool_gateway import load_tool_gateway_config

    path = config_path or (repo_root / ".codetrials" / "tools.yaml")
    if not path.is_file():
        return []
    config = load_tool_gateway_config(path)
    tools: list[ToolRecord] = []
    for definition in config.tools:
        tool_type = "http" if definition.protocol == "http" else "json_rpc"
        status = "unknown" if definition.allowed else "blocked"
        tools.append(_make_tool(
            name=definition.name, tool_type=tool_type,
            description=f"{definition.method} {definition.url}",
            schema={"url": definition.url, "method": definition.method}, trust_status=status,
        ))
    return tools


def discover_tools(
    repo_root: Path, *, mcp_config: Path | None = None, gateway_config: Path | None = None,
) -> list[ToolRecord]:
    tools: list[ToolRecord] = []
    mcp_path = mcp_config or (repo_root / "mcp.json")
    if mcp_path.is_file():
        tools += discover_from_mcp_config(mcp_path)
    tools += discover_from_gateway(repo_root, gateway_config)
    return tools


def tools_dir(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "tools"


def save_tools(repo_root: Path, tools: list[ToolRecord]) -> Path:
    path = tools_dir(repo_root) / "inventory.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps([t.to_dict() for t in tools], indent=2) + "\n", encoding="utf-8")
    return path


def load_tools(repo_root: Path) -> list[ToolRecord]:
    path = tools_dir(repo_root) / "inventory.json"
    if not path.is_file():
        return []
    raw = cast("list[dict[str, object]]", json.loads(path.read_text(encoding="utf-8")))
    return [
        ToolRecord(
            tool_id=str(t["tool_id"]), name=str(t["name"]), type=str(t["type"]),
            trust_status=str(t["trust_status"]),
            capabilities=tuple(cast("list[str]", t["capabilities"])),
            schema_hash=str(t["schema_hash"]), description_hash=str(t["description_hash"]),
            attestation_hash=cast("str | None", t.get("attestation_hash")),
            risk_score_bucket=str(t["risk_score_bucket"]),
            metadata=cast("dict[str, str]", t.get("metadata", {})),
        )
        for t in raw
    ]


def get_tool(repo_root: Path, tool_id: str) -> ToolRecord | None:
    return next((t for t in load_tools(repo_root) if t.tool_id == tool_id), None)


def tools_risk_map_markdown(tools: list[ToolRecord]) -> str:
    lines = ["# Tool risk map", "", "| Tool | Type | Trust | Risk | Capabilities |",
             "|---|---|---|---|---|"]
    for tool in sorted(tools, key=lambda t: t.risk_score_bucket):
        caps = ", ".join(tool.capabilities) or "none"
        lines.append(f"| {tool.name} | {tool.type} | {tool.trust_status} | "
                     f"{tool.risk_score_bucket} | {caps} |")
    return "\n".join(lines) + "\n"


def tools_risk_map_html(tools: list[ToolRecord]) -> str:
    rows = "".join(
        f"<tr><td>{t.name}</td><td>{t.type}</td><td>{t.trust_status}</td>"
        f"<td>{t.risk_score_bucket}</td><td>{', '.join(t.capabilities) or 'none'}</td></tr>"
        for t in tools
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Tool risk map</title>"
        "</head><body><h1>Tool risk map</h1><table border='1' cellpadding='6'>"
        "<tr><th>Tool</th><th>Type</th><th>Trust</th><th>Risk</th><th>Capabilities</th></tr>"
        f"{rows}</table></body></html>\n"
    )
