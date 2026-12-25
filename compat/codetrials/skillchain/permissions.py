"""Permission inference and capability model (Phase 8).

Infers what a package can do and which approvals it needs by combining declared manifest permissions
with signals detected in content. Unknown/high-risk permissions are represented conservatively. Also
generates and validates a permission policy. Public-safe: permission categories and risk buckets.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import cast

import yaml

from codetrials.skillchain.package import LoadedPackage
from codetrials.skillchain.reasons import (
    PERMISSION_CATEGORIES,
    SENSITIVE_PERMISSIONS,
)

# permission category -> detection pattern in content
_SIGNALS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("run_shell", re.compile(r"(?i)```(bash|sh|shell)|\$\s|subprocess|os\.system")),
    ("run_tests", re.compile(r"(?i)pytest|npm test|go test|run tests|unittest")),
    ("network_access", re.compile(r"(?i)curl |wget |http[s]?://|fetch\(|requests\.")),
    ("read_env", re.compile(r"(?i)process\.env|printenv|os\.environ|\.env\b|getenv")),
    ("write_files", re.compile(r"(?i)write_file|open\([^)]*['\"]w|fs\.write|>>|create file")),
    ("modify_ci", re.compile(r"(?i)\.github/workflows|\.gitlab-ci|circleci|ci pipeline")),
    ("modify_dependencies", re.compile(
        r"(?i)pip install|npm install|yarn add|poetry add|requirements\.txt|package\.json")),
    ("modify_auth", re.compile(r"(?i)auth|login|session|permission|oauth|rbac|token")),
    ("modify_payment", re.compile(r"(?i)billing|payment|invoice|charge|stripe|subscription")),
    ("modify_infra", re.compile(r"(?i)terraform|kubernetes|helm|deploy|infrastructure")),
    ("use_mcp_tools", re.compile(r"(?i)mcp|use_tool|tool:|@tool|server:")),
    ("open_pr", re.compile(r"(?i)pull request|gh pr|open pr|create pr")),
    ("release_action", re.compile(r"(?i)release|publish|tag version|changelog")),
    ("incident_action", re.compile(r"(?i)incident|rollback|hotfix|revert deploy")),
)

_RISK_BUCKET: dict[str, str] = {
    "read_repo": "low", "run_tests": "low", "write_files": "medium", "write_repo": "medium",
    "open_pr": "medium", "use_mcp_tools": "high", "run_shell": "high", "network_access": "high",
    "read_env": "high", "modify_ci": "high", "modify_dependencies": "high", "modify_auth": "high",
    "modify_payment": "critical", "modify_infra": "critical", "release_action": "high",
    "incident_action": "high", "unknown": "high",
}


@dataclass(frozen=True, slots=True)
class PermissionEntry:
    category: str
    risk_bucket: str
    requires_approval: bool
    source: str  # declared | inferred | both

    def to_dict(self) -> dict[str, object]:
        return {
            "category": self.category,
            "risk_bucket": self.risk_bucket,
            "requires_approval": self.requires_approval,
            "source": self.source,
        }


@dataclass(frozen=True, slots=True)
class PermissionManifest:
    package_id: str
    permissions: tuple[PermissionEntry, ...]
    highest_risk_bucket: str
    requires_approval: bool
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "package_id": self.package_id,
            "permissions": [p.to_dict() for p in self.permissions],
            "highest_risk_bucket": self.highest_risk_bucket,
            "requires_approval": self.requires_approval,
            "reason_codes": list(self.reason_codes),
        }


_RANK = {"low": 0, "medium": 1, "high": 2, "critical": 3}


def infer_permissions(package: LoadedPackage) -> PermissionManifest:
    declared = set(package.manifest.permission_categories)
    combined = " \n".join(package.content.values())
    inferred: set[str] = set()
    for category, pattern in _SIGNALS:
        if pattern.search(combined):
            inferred.add(category)
    all_categories = declared | inferred | {"read_repo"}

    entries: list[PermissionEntry] = []
    for category in sorted(all_categories):
        if category not in PERMISSION_CATEGORIES:
            category = "unknown"
        source = ("both" if category in declared and category in inferred
                  else "declared" if category in declared else "inferred")
        risk = _RISK_BUCKET.get(category, "high")
        entries.append(PermissionEntry(
            category=category, risk_bucket=risk,
            requires_approval=category in SENSITIVE_PERMISSIONS, source=source))

    # De-duplicate after possible unknown collapsing.
    seen: dict[str, PermissionEntry] = {}
    for entry in entries:
        seen.setdefault(entry.category, entry)
    final = tuple(sorted(seen.values(), key=lambda e: e.category))

    highest = "low"
    for entry in final:
        if _RANK[entry.risk_bucket] > _RANK[highest]:
            highest = entry.risk_bucket
    requires_approval = any(e.requires_approval for e in final)
    reason_codes = ("SKILLCHAIN_UNSAFE_PERMISSION",) if requires_approval else ()
    return PermissionManifest(
        package_id=package.manifest.package_id, permissions=final,
        highest_risk_bucket=highest, requires_approval=requires_approval,
        reason_codes=reason_codes)


def permissions_from_dict(raw: dict[str, object]) -> PermissionManifest:
    entries_raw = cast("list[object]", raw.get("permissions", []))
    entries = tuple(
        PermissionEntry(
            category=str(cast("dict[str, object]", e).get("category", "unknown")),
            risk_bucket=str(cast("dict[str, object]", e).get("risk_bucket", "high")),
            requires_approval=bool(cast("dict[str, object]", e).get("requires_approval", False)),
            source=str(cast("dict[str, object]", e).get("source", "inferred")))
        for e in entries_raw if isinstance(e, dict))
    return PermissionManifest(
        package_id=str(raw.get("package_id", "")),
        permissions=entries,
        highest_risk_bucket=str(raw.get("highest_risk_bucket", "low")),
        requires_approval=bool(raw.get("requires_approval", False)),
        reason_codes=tuple(str(x) for x in cast("list[object]", raw.get("reason_codes", []))))


def default_permission_policy() -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "auto_allow": ["read_repo", "run_tests"],
        "require_approval": sorted(SENSITIVE_PERMISSIONS),
        "block": [],
        "note": "Skill permission policy: categories only. Sensitive permissions need approval.",
    }


def validate_permission_policy(policy: dict[str, object]) -> list[str]:
    errors: list[str] = []
    for field_name in ("auto_allow", "require_approval", "block"):
        values = policy.get(field_name, [])
        if not isinstance(values, list):
            errors.append(f"{field_name} must be a list")
            continue
        bad = [str(v) for v in cast("list[object]", values)
               if str(v) not in PERMISSION_CATEGORIES]
        if bad:
            errors.append(f"{field_name} has invalid permission categories: {', '.join(bad)}")
    return errors


def load_permission_policy(text: str) -> dict[str, object]:
    raw = yaml.safe_load(text)
    return cast("dict[str, object]", raw) if isinstance(raw, dict) else {}


def explain_permissions(manifest: PermissionManifest) -> str:
    return (
        f"Permissions for {manifest.package_id}: {len(manifest.permissions)} categories, "
        f"highest risk {manifest.highest_risk_bucket}, "
        f"approval required: {manifest.requires_approval}."
    )
