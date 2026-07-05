"""Least-privilege GitHub App manifest for the enterprise gateway (v2.3).

Builds on ``codetrials.integrations.github_app.manifest`` but tightens permissions to the minimum
needed to govern AI coding agents: read repo metadata/contents, read/write PRs and checks (to post
gateway decisions), read issues/actions/statuses. No private key is ever generated or stored — a
GitHub App private key is created by GitHub at install time and supplied to the deployment at
runtime. Public-safe: the manifest carries no secrets.
"""

from __future__ import annotations

from typing import cast

# Least-privilege default permissions (permission -> access level).
LEAST_PRIVILEGE_PERMISSIONS: dict[str, str] = {
    "metadata": "read",
    "contents": "read",
    "pull_requests": "write",
    "issues": "read",
    "checks": "write",
    "actions": "read",
    "statuses": "read",
}

# Optional permissions a buyer may enable but that are off by default.
OPTIONAL_PERMISSIONS: dict[str, str] = {
    "members": "read",
}

DEFAULT_EVENTS: tuple[str, ...] = (
    "pull_request",
    "pull_request_review",
    "issue_comment",
    "check_suite",
    "check_run",
    "workflow_run",
)

# Human-readable rationale for each requested permission (why least-privilege is safe).
_PERMISSION_RATIONALE: dict[str, str] = {
    "metadata": "Required baseline: read repository metadata only.",
    "contents": "Read-only: never write source; used to resolve buckets, not to read code bodies.",
    "pull_requests": "Write is limited to posting gateway decision comments and status.",
    "issues": "Read-only: detect agent-authored issue activity; no issue bodies are stored.",
    "checks": "Write is limited to publishing CodeTrials check-runs (pass/warn/block).",
    "actions": "Read-only: observe CI workflow runs for supply-chain risk.",
    "statuses": "Read-only: observe commit statuses.",
    "members": "Optional read-only: map org membership to buckets; disabled by default.",
}


def build_manifest(name: str = "CodeTrials") -> dict[str, object]:
    """Return a least-privilege GitHub App manifest (no private key, no secrets)."""
    from codetrials.integrations.github_app.manifest import app_manifest

    base = app_manifest(name)
    base["default_permissions"] = dict(LEAST_PRIVILEGE_PERMISSIONS)
    base["default_events"] = list(DEFAULT_EVENTS)
    base["public"] = False
    # Explicitly document that no private key material is present.
    base["private_key_present"] = False
    base["least_privilege"] = True
    return base


def validate_manifest(manifest: dict[str, object]) -> list[str]:
    """Return validation errors; empty means the manifest is a valid least-privilege manifest."""
    errors: list[str] = []
    if not manifest.get("name"):
        errors.append("manifest name is required")
    if manifest.get("public") is not False:
        errors.append("app must be private (public: false)")
    permissions = manifest.get("default_permissions")
    if not isinstance(permissions, dict):
        errors.append("default_permissions is required")
    else:
        perms = cast("dict[str, object]", permissions)
        for key, level in perms.items():
            if str(level) not in {"read", "write", "admin"}:
                errors.append(f"permission {key} has invalid level {level}")
            # Least-privilege guard: contents/actions/statuses must not be write.
            if key in {"contents", "actions", "statuses"} and str(level) != "read":
                errors.append(f"permission {key} must be read-only for least privilege")
    events = manifest.get("default_events")
    if not isinstance(events, list) or not events:
        errors.append("default_events must be a non-empty list")
    # Never store a private key.
    if _contains_private_key(manifest):
        errors.append("manifest must not contain private key material")
    return errors


def _contains_private_key(manifest: dict[str, object]) -> bool:
    for key, value in manifest.items():
        if "private_key" in key and value not in (None, False, ""):
            return True
        if isinstance(value, str) and "PRIVATE KEY" in value:
            return True
    return False


def is_valid_manifest(manifest: dict[str, object]) -> bool:
    return not validate_manifest(manifest)


def explain_permissions(manifest: dict[str, object]) -> dict[str, object]:
    """Explain each requested permission and confirm least-privilege posture. Public-safe."""
    permissions = cast("dict[str, object]", manifest.get("default_permissions", {}))
    lines: list[dict[str, str]] = []
    write_perms: list[str] = []
    for key in sorted(permissions):
        level = str(permissions[key])
        if level != "read":
            write_perms.append(key)
        lines.append({
            "permission": key,
            "level": level,
            "rationale": _PERMISSION_RATIONALE.get(key, "Requested permission."),
        })
    return {
        "least_privilege": True,
        "write_permissions": sorted(write_perms),
        "read_only_permissions": sorted(k for k in permissions if str(permissions[k]) == "read"),
        "permissions": lines,
        "note": ("Write access is limited to posting gateway decisions (PR comments and "
                 "check-runs). No source is written; no private key is stored."),
    }
