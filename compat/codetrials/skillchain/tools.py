"""MCP and tool contract analysis (Phase 11).

Analyzes MCP tools and external tool contracts referenced by a package. Assigns tool categories and
risk buckets, flags tools that require approval, and treats unknown tools conservatively. Generates
a tool policy. Public-safe: tool ids (hashed), categories, permission categories, and risk buckets.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from codetrials.skillchain.common import make_id
from codetrials.skillchain.package import LoadedPackage
from codetrials.skillchain.reasons import SENSITIVE_TOOL_CATEGORIES

# tool category -> (detection pattern, permission categories)
_TOOL_SIGNALS: tuple[tuple[str, re.Pattern[str], tuple[str, ...]], ...] = (
    ("filesystem", re.compile(r"(?i)filesystem|read_file|write_file|fs\.|list_dir"),
     ("read_repo", "write_files")),
    ("git", re.compile(r"(?i)\bgit\b|git_|commit|branch|checkout"),
     ("read_repo", "write_repo")),
    ("network", re.compile(r"(?i)http[s]?://|fetch|web_search|curl|requests\."),
     ("network_access",)),
    ("database", re.compile(r"(?i)database|postgres|mysql|sql|query_db|mongo"),
     ("read_repo", "modify_infra")),
    ("secrets", re.compile(r"(?i)secret|vault|credential|keychain|token_store"),
     ("read_env",)),
    ("ci", re.compile(r"(?i)\bci\b|github action|workflow|pipeline"),
     ("modify_ci",)),
    ("deployment", re.compile(r"(?i)deploy|kubernetes|terraform|helm|release_action"),
     ("modify_infra", "release_action")),
)

_RISK: dict[str, str] = {
    "filesystem": "medium", "git": "medium", "network": "high", "database": "high",
    "secrets": "critical", "ci": "high", "deployment": "critical", "unknown": "high",
}


@dataclass(frozen=True, slots=True)
class ToolContract:
    tool_id: str
    tool_category: str
    permission_categories: tuple[str, ...]
    risk_bucket: str
    requires_approval: bool
    evidence_hashes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "tool_id": self.tool_id,
            "tool_category": self.tool_category,
            "permission_categories": list(self.permission_categories),
            "risk_bucket": self.risk_bucket,
            "requires_approval": self.requires_approval,
            "evidence_hashes": list(self.evidence_hashes),
        }


@dataclass(frozen=True, slots=True)
class ToolAnalysis:
    package_id: str
    tools: tuple[ToolContract, ...]
    requires_approval: bool
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "package_id": self.package_id,
            "tools": [t.to_dict() for t in self.tools],
            "requires_approval": self.requires_approval,
            "reason_codes": list(self.reason_codes),
        }


def analyze_tools(package: LoadedPackage) -> ToolAnalysis:
    from codetrials.skillchain.common import sha

    combined = " \n".join(package.content.values())
    contracts: list[ToolContract] = []
    mentions_tool = bool(re.search(r"(?i)mcp|tool:|@tool|use_tool", combined))
    for category, pattern, perms in _TOOL_SIGNALS:
        if pattern.search(combined):
            risk = _RISK.get(category, "high")
            requires = category in SENSITIVE_TOOL_CATEGORIES
            contracts.append(ToolContract(
                tool_id=make_id("cttool", [package.manifest.package_id, category]),
                tool_category=category, permission_categories=perms, risk_bucket=risk,
                requires_approval=requires, evidence_hashes=(sha(f"{category}-ref"),)))
    if mentions_tool and not contracts:
        contracts.append(ToolContract(
            tool_id=make_id("cttool", [package.manifest.package_id, "unknown"]),
            tool_category="unknown", permission_categories=("use_mcp_tools",),
            risk_bucket="high", requires_approval=True, evidence_hashes=()))
    requires_approval = any(t.requires_approval for t in contracts)
    reason_codes = ("SKILLCHAIN_MCP_TOOL_RISK",) if requires_approval else ()
    return ToolAnalysis(
        package_id=package.manifest.package_id, tools=tuple(contracts),
        requires_approval=requires_approval, reason_codes=reason_codes)


def default_tool_policy() -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "auto_allow_categories": ["filesystem", "git"],
        "require_approval_categories": sorted(SENSITIVE_TOOL_CATEGORIES),
        "block_categories": [],
        "unknown_tool_action": "require_approval",
        "note": "Tool policy: categories only. Unknown tools require approval.",
    }


def explain_tools(analysis: ToolAnalysis) -> str:
    return (
        f"Tool analysis for {analysis.package_id}: {len(analysis.tools)} tool(s), "
        f"approval required: {analysis.requires_approval}."
    )
