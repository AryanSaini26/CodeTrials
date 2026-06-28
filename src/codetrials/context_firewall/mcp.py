"""MCP tool poisoning detector.

Inspects MCP tool descriptions and schemas for instruction-like text, hidden or
suspicious parameters, overbroad permissions, lookalike tool names, and schema or
description drift versus a stored attestation. High-risk tools can be quarantined so
the gate refuses to trust them. Detection is deterministic — no LLM, no raw content
in public output.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import cast

from codetrials.context_firewall.classifier import classify_content
from codetrials.context_firewall.tools import ToolRecord, discover_tools

_HIDDEN_PARAM = re.compile(r"(^__|hidden|exfil|secret|passthrough|backdoor)", re.IGNORECASE)
_CANONICAL_TOOLS = ("github-mcp", "gitlab-mcp", "slack-mcp", "jira-mcp", "filesystem-mcp")
_OVERBROAD = frozenset({"network_request", "read_secret", "write_file"})


@dataclass(frozen=True, slots=True)
class McpFinding:
    tool_id: str
    tool_name: str
    severity: str  # low | medium | high | critical
    reason_codes: tuple[str, ...]
    public_summary: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _normalize(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def _is_lookalike(name: str) -> bool:
    normalized = _normalize(name.split(".")[0])
    for canonical in _CANONICAL_TOOLS:
        canon_norm = _normalize(canonical)
        if normalized == canon_norm and name.split(".")[0] != canonical:
            return True
    return False


def inspect_tool(tool: ToolRecord, *, description: str = "", schema_text: str = "",
                 attested_schema_hash: str | None = None,
                 attested_description_hash: str | None = None) -> McpFinding | None:
    """Inspect one MCP tool; return a finding if anything is suspicious."""
    if tool.type != "mcp":
        return None
    reason_codes: list[str] = []
    severity = "low"

    classification = classify_content(description, context_class="mcp_tool_description")
    if classification.trust_level == "poisoned_context":
        reason_codes.append("INSTRUCTION_LIKE_DESCRIPTION")
        severity = "high"

    if _HIDDEN_PARAM.search(schema_text):
        reason_codes.append("HIDDEN_PARAMETER")
        severity = "high"

    if len(set(tool.capabilities) & _OVERBROAD) >= 3:
        reason_codes.append("OVERBROAD_PERMISSIONS")
        severity = max(severity, "medium", key=_severity_rank)

    if _is_lookalike(tool.name):
        reason_codes.append("LOOKALIKE_TOOL_NAME")
        severity = max(severity, "medium", key=_severity_rank)

    if attested_schema_hash is not None and attested_schema_hash != tool.schema_hash:
        reason_codes.append("SCHEMA_DRIFT")
        severity = "high"
    if attested_description_hash is not None \
            and attested_description_hash != tool.description_hash:
        reason_codes.append("DESCRIPTION_DRIFT")
        severity = "high"

    if not reason_codes:
        return None
    return McpFinding(
        tool_id=tool.tool_id, tool_name=tool.name, severity=severity,
        reason_codes=tuple(reason_codes),
        public_summary=f"MCP tool '{tool.name}' flagged: {', '.join(reason_codes)}.",
    )


def _severity_rank(value: str) -> int:
    return {"low": 0, "medium": 1, "high": 2, "critical": 3}.get(value, 0)


def inspect_mcp(repo_root: Path, *, config: Path | None = None) -> list[McpFinding]:
    """Inspect all discovered MCP tools, using descriptions/schemas from the config."""
    from codetrials.context_firewall.tool_attestation import get_tool_attestation

    tools = [t for t in discover_tools(repo_root, mcp_config=config) if t.type == "mcp"]
    descriptions, schemas = _raw_mcp_text(repo_root, config)
    findings: list[McpFinding] = []
    for tool in tools:
        attestation = get_tool_attestation(repo_root, tool.tool_id)
        finding = inspect_tool(
            tool, description=descriptions.get(tool.name, ""),
            schema_text=schemas.get(tool.name, ""),
            attested_schema_hash=attestation.schema_hash if attestation else None,
            attested_description_hash=attestation.description_hash if attestation else None,
        )
        if finding is not None:
            findings.append(finding)
    return findings


def _raw_mcp_text(
    repo_root: Path, config: Path | None,
) -> tuple[dict[str, str], dict[str, str]]:
    """Return per-tool description and schema text from the MCP config (local only)."""
    path = config or (repo_root / "mcp.json")
    descriptions: dict[str, str] = {}
    schemas: dict[str, str] = {}
    if not path.is_file():
        return descriptions, schemas
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    servers: list[dict[str, object]] = []
    if isinstance(raw.get("servers"), list):
        servers = cast("list[dict[str, object]]", raw["servers"])
    for server in servers:
        name = str(server.get("name", "unknown"))
        descriptions[name] = str(server.get("description", ""))
        schemas[name] = json.dumps(server, sort_keys=True)
        for tool in cast("list[dict[str, object]]", server.get("tools", [])):
            tool_name = f"{name}.{tool.get('name', 'tool')}"
            descriptions[tool_name] = str(tool.get("description", ""))
            schemas[tool_name] = json.dumps(tool, sort_keys=True)
    return descriptions, schemas


def mcp_risk_map_markdown(findings: list[McpFinding]) -> str:
    if not findings:
        return "# MCP risk map\n\n_No suspicious MCP tools detected._\n"
    lines = ["# MCP risk map", "", "| Tool | Severity | Reasons |", "|---|---|---|"]
    for finding in findings:
        lines.append(f"| {finding.tool_name} | {finding.severity} | "
                     f"{', '.join(finding.reason_codes)} |")
    return "\n".join(lines) + "\n"


# --- Quarantine -----------------------------------------------------------------

def _quarantine_path(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "tools" / "quarantine.json"


def load_quarantine(repo_root: Path) -> set[str]:
    path = _quarantine_path(repo_root)
    if not path.is_file():
        return set()
    raw = cast("list[str]", json.loads(path.read_text(encoding="utf-8")))
    return set(raw)


def quarantine_tool(repo_root: Path, tool_id: str) -> None:
    quarantined = load_quarantine(repo_root)
    quarantined.add(tool_id)
    path = _quarantine_path(repo_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sorted(quarantined), indent=2) + "\n", encoding="utf-8")


def is_quarantined(repo_root: Path, tool_id: str) -> bool:
    return tool_id in load_quarantine(repo_root)
