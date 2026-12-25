"""Least-privilege GitHub App manifests for Production Pilot Runtime."""

from __future__ import annotations

import json
from typing import Literal, cast

from codetrials.risk import scan_and_redact

GitHubAppProfile = Literal["observe-only", "pr-protection", "adr-monitoring", "trust-evidence"]

PROFILE_PERMISSIONS: dict[GitHubAppProfile, dict[str, str]] = {
    "observe-only": {
        "metadata": "read",
        "pull_requests": "read",
        "issues": "read",
        "checks": "read",
        "actions": "read",
        "statuses": "read",
    },
    "pr-protection": {
        "metadata": "read",
        "contents": "read",
        "pull_requests": "write",
        "issues": "read",
        "checks": "write",
        "actions": "read",
        "statuses": "read",
    },
    "adr-monitoring": {
        "metadata": "read",
        "pull_requests": "read",
        "issues": "read",
        "checks": "read",
        "actions": "read",
        "statuses": "read",
    },
    "trust-evidence": {
        "metadata": "read",
        "contents": "read",
        "checks": "read",
        "actions": "read",
        "statuses": "read",
    },
}

PROFILE_EVENTS: dict[GitHubAppProfile, tuple[str, ...]] = {
    "observe-only": ("pull_request", "check_run", "workflow_run"),
    "pr-protection": ("pull_request", "pull_request_review", "check_run", "check_suite"),
    "adr-monitoring": ("pull_request", "issue_comment", "check_run", "workflow_run"),
    "trust-evidence": ("check_run", "check_suite", "workflow_run"),
}

_RATIONALE: dict[str, str] = {
    "metadata": "Baseline GitHub App permission; repository metadata only.",
    "contents": "Read-only evidence lookup; pilot artifacts remain source-free.",
    "pull_requests": "Read or post protection feedback depending on the selected profile.",
    "issues": "Read-only agent activity context; issue bodies are not persisted by default.",
    "checks": "Read or publish CodeTrials check-runs depending on profile.",
    "actions": "Read-only workflow-run observation for CI context.",
    "statuses": "Read-only commit status observation.",
}


def profile_names() -> tuple[GitHubAppProfile, ...]:
    return ("observe-only", "pr-protection", "adr-monitoring", "trust-evidence")


def build_manifest(
    profile: GitHubAppProfile = "observe-only",
    *,
    name: str = "CodeTrials Pilot Runtime",
    url: str = "https://github.com/AryanSaini26/CodeTrials",
    webhook_url: str = "https://example.invalid/codetrials/pilot/webhook",
) -> dict[str, object]:
    if profile not in PROFILE_PERMISSIONS:
        raise ValueError(f"unknown GitHub App profile: {profile}")
    return {
        "name": name,
        "url": url,
        "hook_attributes": {"url": webhook_url, "active": True},
        "redirect_url": webhook_url,
        "public": False,
        "profile": profile,
        "source_free": True,
        "least_privilege": True,
        "private_key_present": False,
        "default_permissions": dict(PROFILE_PERMISSIONS[profile]),
        "default_events": list(PROFILE_EVENTS[profile]),
        "note": "No private key is generated or stored by CodeTrials.",
    }


def validate_manifest(manifest: dict[str, object]) -> list[str]:
    errors: list[str] = []
    if not manifest.get("name"):
        errors.append("manifest name is required")
    if manifest.get("public") is not False:
        errors.append("GitHub App must be private (public: false)")
    if manifest.get("private_key_present") not in (False, None):
        errors.append("manifest must not contain private key material")
    profile = manifest.get("profile")
    if profile not in PROFILE_PERMISSIONS:
        errors.append("profile must be one of: " + ", ".join(profile_names()))
    permissions = manifest.get("default_permissions")
    if not isinstance(permissions, dict):
        errors.append("default_permissions is required")
    else:
        perms = cast("dict[str, object]", permissions)
        for permission, level in perms.items():
            if str(level) not in {"read", "write"}:
                errors.append(f"permission {permission} has invalid level {level}")
            if permission == "contents" and str(level) != "read":
                errors.append("contents permission must remain read-only")
        if profile == "observe-only" and any(str(level) == "write" for level in perms.values()):
            errors.append("observe-only profile must not request write permissions")
    events = manifest.get("default_events")
    if not isinstance(events, list) or not events:
        errors.append("default_events must be a non-empty list")
    sanitized = scan_and_redact(json.dumps(manifest, sort_keys=True), "github-app-manifest.json")
    if sanitized.matches:
        errors.append("manifest must not contain secret-like values")
    if _contains_private_key(manifest):
        errors.append("manifest must not contain private key material")
    return errors


def _contains_private_key(value: object) -> bool:
    if isinstance(value, dict):
        mapping = cast("dict[object, object]", value)
        for key, nested in mapping.items():
            if "private_key" in str(key).lower() and nested not in (False, None, ""):
                return True
            if _contains_private_key(nested):
                return True
    elif isinstance(value, list):
        items = cast("list[object]", value)
        return any(_contains_private_key(item) for item in items)
    elif isinstance(value, str):
        return "PRIVATE KEY" in value
    return False


def is_valid_manifest(manifest: dict[str, object]) -> bool:
    return not validate_manifest(manifest)


def explain_permissions(manifest: dict[str, object]) -> dict[str, object]:
    permissions = cast("dict[str, object]", manifest.get("default_permissions", {}))
    write_permissions = sorted(
        permission for permission, level in permissions.items() if str(level) == "write"
    )
    read_permissions = sorted(
        permission for permission, level in permissions.items() if str(level) == "read"
    )
    return {
        "profile": manifest.get("profile", "unknown"),
        "least_privilege": not validate_manifest(manifest),
        "write_permissions": write_permissions,
        "read_only_permissions": read_permissions,
        "permissions": [
            {
                "permission": permission,
                "level": str(permissions[permission]),
                "rationale": _RATIONALE.get(permission, "Requested pilot permission."),
            }
            for permission in sorted(permissions)
        ],
        "note": (
            "Pilot manifests are source-free and never include private key material. "
            "Observe-only has no write permissions."
        ),
    }
