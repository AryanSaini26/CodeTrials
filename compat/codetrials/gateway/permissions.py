"""Permission inference and verification (Phase 7).

Infers and verifies the permissions a tool exercises from its category, declared permissions, and
capability signals. High-risk permissions are flagged; unknown capabilities are treated
conservatively. Public-safe: permission categories, risk buckets, and a verification status.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.gateway.reasons import PERMISSION_CATEGORIES, SENSITIVE_PERMISSIONS
from codetrials.gateway.tools import GatewayTool

_RISK_FOR: dict[str, str] = {
    "git_read": "low", "git_write": "medium", "github_issue_read": "low",
    "github_issue_write": "medium", "github_pr_create": "medium", "github_pr_merge": "high",
    "ci_read": "low", "ci_write": "high", "test_run": "low", "shell_run": "high",
    "network_access": "high", "package_install": "high", "dependency_modify": "high",
    "file_read": "low", "file_write": "medium", "secret_read": "critical",
    "database_read": "medium", "database_write": "high", "cloud_read": "medium", "cloud_write":
    "high",
    "deployment_action": "critical", "release_action": "high", "incident_action": "high",
    "slack_post": "medium", "jira_write": "medium", "linear_write": "medium",
    "mcp_tool_call": "medium", "unknown": "high",
}

_RANK = {"low": 0, "medium": 1, "high": 2, "critical": 3}


@dataclass(frozen=True, slots=True)
class PermissionEntry:
    category: str
    risk_bucket: str
    requires_approval: bool

    def to_dict(self) -> dict[str, object]:
        return {
            "category": self.category,
            "risk_bucket": self.risk_bucket,
            "requires_approval": self.requires_approval,
        }


@dataclass(frozen=True, slots=True)
class PermissionManifest:
    tool_id: str
    permissions: tuple[PermissionEntry, ...]
    highest_risk_bucket: str
    requires_approval: bool
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "tool_id": self.tool_id,
            "permissions": [p.to_dict() for p in self.permissions],
            "highest_risk_bucket": self.highest_risk_bucket,
            "requires_approval": self.requires_approval,
            "reason_codes": list(self.reason_codes),
        }


def infer_permissions(tool: GatewayTool) -> PermissionManifest:
    entries: list[PermissionEntry] = []
    for category in tool.permission_categories or ("unknown",):
        normalized = category if category in PERMISSION_CATEGORIES else "unknown"
        entries.append(PermissionEntry(
            category=normalized,
            risk_bucket=_RISK_FOR.get(normalized, "high"),
            requires_approval=normalized in SENSITIVE_PERMISSIONS))
    seen: dict[str, PermissionEntry] = {}
    for entry in entries:
        seen.setdefault(entry.category, entry)
    final = tuple(sorted(seen.values(), key=lambda e: e.category))
    highest = "low"
    for entry in final:
        if _RANK[entry.risk_bucket] > _RANK[highest]:
            highest = entry.risk_bucket
    requires_approval = any(e.requires_approval for e in final)
    reason_codes = ("GATEWAY_UNSAFE_PERMISSION",) if requires_approval else ()
    return PermissionManifest(
        tool_id=tool.tool_id, permissions=final, highest_risk_bucket=highest,
        requires_approval=requires_approval, reason_codes=reason_codes)


def verify_permissions(tool: GatewayTool, manifest: PermissionManifest) -> dict[str, object]:
    """Confirm the inferred permissions match the tool's declared permissions."""
    declared = set(tool.permission_categories) or {"unknown"}
    inferred = {p.category for p in manifest.permissions}
    extra = sorted(inferred - declared - {"unknown"})
    return {
        "tool_id": tool.tool_id,
        "verified": not extra,
        "unexpected_permissions": extra,
        "highest_risk_bucket": manifest.highest_risk_bucket,
        "reason_codes": list(manifest.reason_codes),
    }


def permissions_from_dict(raw: dict[str, object]) -> PermissionManifest:
    entries_raw = cast("list[object]", raw.get("permissions", []))
    entries = tuple(
        PermissionEntry(
            category=str(cast("dict[str, object]", e).get("category", "unknown")),
            risk_bucket=str(cast("dict[str, object]", e).get("risk_bucket", "high")),
            requires_approval=bool(cast("dict[str, object]", e).get("requires_approval", False)))
        for e in entries_raw if isinstance(e, dict))
    return PermissionManifest(
        tool_id=str(raw.get("tool_id", "")),
        permissions=entries,
        highest_risk_bucket=str(raw.get("highest_risk_bucket", "low")),
        requires_approval=bool(raw.get("requires_approval", False)),
        reason_codes=tuple(str(x) for x in cast("list[object]", raw.get("reason_codes", []))))


def explain_permissions(manifest: PermissionManifest) -> str:
    return (
        f"Permissions for {manifest.tool_id}: {len(manifest.permissions)} categories, "
        f"highest risk {manifest.highest_risk_bucket}, approval "
        f"{manifest.requires_approval}."
    )
