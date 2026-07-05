"""Tool and MCP server registry (Phase 4).

Registers MCP servers and tools that agents can call, from public-safe fixture manifests. Raw URLs,
paths, secrets, and private text are never emitted — only categories, identity hashes, auth modes,
signature statuses, and risk buckets.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.gateway.common import hash_obj, make_id, public_summary
from codetrials.gateway.reasons import TOOL_CATEGORIES

_AUTH_MODES = frozenset({"none", "oauth", "token", "local", "fixture", "unknown"})

# tool category -> default permission categories it can exercise.
_CATEGORY_PERMISSIONS: dict[str, tuple[str, ...]] = {
    "git": ("git_read", "git_write"),
    "github": ("github_issue_read", "github_issue_write", "github_pr_create"),
    "ci": ("ci_read", "ci_write"),
    "shell": ("shell_run", "file_read", "file_write"),
    "network": ("network_access",),
    "database": ("database_read", "database_write"),
    "secrets": ("secret_read",),
    "cloud": ("cloud_read", "cloud_write"),
    "deployment": ("deployment_action", "release_action"),
    "mcp": ("mcp_tool_call",),
    "unknown": ("unknown",),
}

_CATEGORY_RISK: dict[str, str] = {
    "git": "low", "github": "medium", "ci": "high", "shell": "high", "network": "high",
    "database": "high", "secrets": "critical", "cloud": "high", "deployment": "critical",
    "mcp": "medium", "unknown": "high",
}


@dataclass(frozen=True, slots=True)
class GatewayTool:
    tool_id: str
    schema_version: str
    tool_category: str
    server_id: str
    capability_categories: tuple[str, ...]
    permission_categories: tuple[str, ...]
    auth_mode: str
    signature_status: str
    risk_bucket: str
    status: str
    name_hash: str

    def to_dict(self) -> dict[str, object]:
        return {
            "tool_id": self.tool_id,
            "schema_version": self.schema_version,
            "tool_category": self.tool_category,
            "server_id": self.server_id,
            "capability_categories": list(self.capability_categories),
            "permission_categories": list(self.permission_categories),
            "auth_mode": self.auth_mode,
            "signature_status": self.signature_status,
            "risk_bucket": self.risk_bucket,
            "status": self.status,
            "name_hash": self.name_hash,
        }


@dataclass(frozen=True, slots=True)
class GatewayServer:
    server_id: str
    schema_version: str
    server_category: str
    auth_mode: str
    tool_count: int
    signature_status: str
    risk_bucket: str
    status: str
    name_hash: str

    def to_dict(self) -> dict[str, object]:
        return {
            "server_id": self.server_id,
            "schema_version": self.schema_version,
            "server_category": self.server_category,
            "auth_mode": self.auth_mode,
            "tool_count": self.tool_count,
            "signature_status": self.signature_status,
            "risk_bucket": self.risk_bucket,
            "status": self.status,
            "name_hash": self.name_hash,
        }


def _category(raw: dict[str, object], key: str = "tool_category") -> str:
    value = str(raw.get(key, "unknown"))
    return value if value in TOOL_CATEGORIES else "unknown"


def register_tool(fixture: dict[str, object]) -> GatewayTool:
    category = _category(fixture)
    name = str(fixture.get("name", "tool"))
    declared_perms = tuple(str(p) for p in cast("list[object]",
                                                fixture.get("permission_categories", [])))
    permissions = declared_perms or _CATEGORY_PERMISSIONS.get(category, ("unknown",))
    auth = str(fixture.get("auth_mode", "unknown"))
    signature = str(fixture.get("signature_status", "unknown"))
    server = str(fixture.get("server_id", "")) or make_id("ctserver", [name, "server"])
    return GatewayTool(
        tool_id=make_id("cttool", [name, category]),
        schema_version="1.0",
        tool_category=category,
        server_id=server,
        capability_categories=tuple(str(c) for c in cast(
            "list[object]", fixture.get("capability_categories", []))) or (category,),
        permission_categories=permissions,
        auth_mode=auth if auth in _AUTH_MODES else "unknown",
        signature_status=signature if signature in {"valid", "invalid", "missing", "unknown"}
        else "unknown",
        risk_bucket=_CATEGORY_RISK.get(category, "high"),
        status="tool_registered",
        name_hash=hash_obj({"name": public_summary(name)}),
    )


def register_server(fixture: dict[str, object]) -> GatewayServer:
    category = str(fixture.get("server_category", fixture.get("category", "mcp")))
    if category not in TOOL_CATEGORIES:
        category = "mcp"
    name = str(fixture.get("name", "server"))
    auth = str(fixture.get("auth_mode", "unknown"))
    tools = fixture.get("tools", [])
    tool_count = len(cast("list[object]", tools)) if isinstance(tools, list) else 0
    return GatewayServer(
        server_id=make_id("ctserver", [name, category]),
        schema_version="1.0",
        server_category=category,
        auth_mode=auth if auth in _AUTH_MODES else "unknown",
        tool_count=tool_count,
        signature_status=str(fixture.get("signature_status", "unknown")),
        risk_bucket=_CATEGORY_RISK.get(category, "high"),
        status="tool_registered",
        name_hash=hash_obj({"name": public_summary(name)}),
    )


def tool_from_dict(raw: dict[str, object]) -> GatewayTool:
    def _tup(key: str) -> tuple[str, ...]:
        return tuple(str(x) for x in cast("list[object]", raw.get(key, [])))

    return GatewayTool(
        tool_id=str(raw.get("tool_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        tool_category=str(raw.get("tool_category", "unknown")),
        server_id=str(raw.get("server_id", "")),
        capability_categories=_tup("capability_categories"),
        permission_categories=_tup("permission_categories"),
        auth_mode=str(raw.get("auth_mode", "unknown")),
        signature_status=str(raw.get("signature_status", "unknown")),
        risk_bucket=str(raw.get("risk_bucket", "unknown")),
        status=str(raw.get("status", "tool_registered")),
        name_hash=str(raw.get("name_hash", "")),
    )


def server_from_dict(raw: dict[str, object]) -> GatewayServer:
    return GatewayServer(
        server_id=str(raw.get("server_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        server_category=str(raw.get("server_category", "mcp")),
        auth_mode=str(raw.get("auth_mode", "unknown")),
        tool_count=int(cast("int", raw.get("tool_count", 0)) or 0),
        signature_status=str(raw.get("signature_status", "unknown")),
        risk_bucket=str(raw.get("risk_bucket", "unknown")),
        status=str(raw.get("status", "tool_registered")),
        name_hash=str(raw.get("name_hash", "")),
    )


def explain_tool(tool: GatewayTool) -> str:
    return (
        f"Tool {tool.tool_id} ({tool.tool_category}): auth {tool.auth_mode}, signature "
        f"{tool.signature_status}, risk {tool.risk_bucket}, status {tool.status}."
    )
