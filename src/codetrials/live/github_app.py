"""Least-privilege GitHub App manifests for v3.4 live pilots."""

from __future__ import annotations

import json
from typing import Literal, cast

from codetrials.risk import scan_and_redact

GitHubLiveProfile = Literal["observe-only", "comment-only", "check-required", "strict-gate"]

PROFILE_PERMISSIONS: dict[GitHubLiveProfile, dict[str, str]] = {
    "observe-only": {
        "metadata": "read",
        "pull_requests": "read",
        "checks": "read",
        "actions": "read",
    },
    "comment-only": {
        "metadata": "read",
        "pull_requests": "write",
        "checks": "read",
        "actions": "read",
    },
    "check-required": {
        "metadata": "read",
        "pull_requests": "read",
        "checks": "write",
        "actions": "read",
    },
    "strict-gate": {
        "metadata": "read",
        "pull_requests": "write",
        "checks": "write",
        "actions": "read",
        "contents": "read",
        "statuses": "read",
    },
}

PROFILE_EVENTS: dict[GitHubLiveProfile, tuple[str, ...]] = {
    "observe-only": ("pull_request", "check_run", "check_suite", "workflow_run"),
    "comment-only": ("pull_request", "pull_request_review", "issue_comment"),
    "check-required": ("pull_request", "check_run", "check_suite", "workflow_run"),
    "strict-gate": (
        "pull_request",
        "pull_request_review",
        "issue_comment",
        "check_run",
        "check_suite",
        "workflow_run",
        "push",
    ),
}

PERMISSION_RATIONALE: dict[str, str] = {
    "metadata": "Required baseline GitHub App permission.",
    "pull_requests": "Read pull request event categories or write source-free assurance comments.",
    "checks": "Read CI status buckets or write CodeTrials assurance check-runs.",
    "actions": "Read workflow-run status buckets for CI evidence.",
    "contents": "Read-only strict-gate metadata lookup; source and diffs are not stored.",
    "statuses": "Read commit status buckets when strict-gate mode needs additional CI context.",
}


def profile_names() -> tuple[GitHubLiveProfile, ...]:
    return ("observe-only", "comment-only", "check-required", "strict-gate")


def build_manifest(
    profile: GitHubLiveProfile = "observe-only",
    *,
    name: str = "CodeTrials Live Pilot",
    webhook_url: str = "https://example.invalid/codetrials/live/webhook",
) -> dict[str, object]:
    if profile not in PROFILE_PERMISSIONS:
        raise ValueError(f"unknown GitHub App profile: {profile}")
    return {
        "name": name,
        "url": "https://github.com/AryanSaini26/CodeTrials",
        "hook_attributes": {"url": webhook_url, "active": True},
        "redirect_url": webhook_url,
        "public": False,
        "profile": profile,
        "source_free": True,
        "least_privilege": True,
        "private_key_present": False,
        "default_permissions": dict(PROFILE_PERMISSIONS[profile]),
        "default_events": list(PROFILE_EVENTS[profile]),
        "note": (
            "No private key is generated or stored by CodeTrials. "
            "Webhook payloads are normalized into source-free hashes and buckets."
        ),
    }


def validate_manifest(manifest: dict[str, object]) -> list[str]:
    errors: list[str] = []
    if not manifest.get("name"):
        errors.append("manifest name is required")
    if manifest.get("public") is not False:
        errors.append("manifest must be private (public: false)")
    if manifest.get("private_key_present") not in (False, None):
        errors.append("manifest must not include private key material")
    profile = manifest.get("profile")
    if profile not in PROFILE_PERMISSIONS:
        errors.append("profile must be one of: " + ", ".join(profile_names()))
    permissions = manifest.get("default_permissions")
    if not isinstance(permissions, dict):
        errors.append("default_permissions is required")
    else:
        perms = cast("dict[str, object]", permissions)
        expected = PROFILE_PERMISSIONS.get(cast("GitHubLiveProfile", profile), {})
        for permission, level in perms.items():
            if permission not in expected:
                errors.append(f"permission {permission} is not allowed for profile {profile}")
            if str(level) not in {"read", "write"}:
                errors.append(f"permission {permission} has invalid level {level}")
            if permission == "contents" and str(level) != "read":
                errors.append("contents permission must remain read-only")
        if profile == "observe-only" and any(str(level) == "write" for level in perms.values()):
            errors.append("observe-only profile must not request write permissions")
    events = manifest.get("default_events")
    if not isinstance(events, list) or not events:
        errors.append("default_events must be a non-empty list")
    if _contains_private_key(manifest):
        errors.append("manifest must not contain private key material")
    sanitized = scan_and_redact(json.dumps(manifest, sort_keys=True), "github-app-manifest.json")
    if sanitized.matches:
        errors.append("manifest must not contain secret-like values")
    return errors


def _contains_private_key(value: object) -> bool:
    if isinstance(value, dict):
        for key, nested in cast("dict[object, object]", value).items():
            if "private_key" in str(key).lower() and nested not in (False, None, ""):
                return True
            if _contains_private_key(nested):
                return True
    elif isinstance(value, list):
        return any(_contains_private_key(item) for item in cast("list[object]", value))
    elif isinstance(value, str):
        upper = value.upper()
        return "-----BEGIN" in upper and "PRIVATE KEY-----" in upper
    return False


def render_permissions(profile: GitHubLiveProfile = "observe-only") -> str:
    manifest = build_manifest(profile)
    permissions = cast("dict[str, object]", manifest["default_permissions"])
    lines = [
        "# CodeTrials live GitHub App permissions",
        "",
        f"Profile: `{profile}`",
        "",
        "CodeTrials stores source-free hashes, categories, buckets, reason codes, and proofs only.",
        "It does not collect source code, raw diffs, PR bodies, comments, repo names, URLs, "
        "usernames, emails, secrets, or private key material.",
        "",
        "| Permission | Level | Why it is needed |",
        "| --- | --- | --- |",
    ]
    for permission in sorted(permissions):
        lines.append(
            f"| `{permission}` | `{permissions[permission]}` | "
            f"{PERMISSION_RATIONALE.get(permission, 'Pilot permission.')} |"
        )
    lines.extend((
        "",
        "Live publishing remains dry-run by default and requires an explicit `--confirm` flag.",
    ))
    return "\n".join(lines) + "\n"
