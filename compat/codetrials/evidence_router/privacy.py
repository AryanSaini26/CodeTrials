"""Source-free privacy guards for Evidence Router public artifacts (Phase 24).

Reinforces the source-free invariant for the Evidence Router area: rejects raw destinations, webhook
URLs, Slack/Jira/Linear/PagerDuty/Splunk/Datadog/Elastic identifiers, cloud/IAM identifiers, raw
provider payloads, raw labels (names, URLs, repo/branch/org names, paths, emails), secret-like
values, and unsupported public (fake) claims before any artifact is persisted or served, and scans
an artifact tree for violations. Reuses the shared forbidden-key and secret-scanning helpers.
"""

from __future__ import annotations

import contextlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.evidence_router.common import find_forbidden_keys
from codetrials.risk import scan_and_redact

# Raw keys that must never appear in a public Evidence Router artifact.
RAW_ROUTER_KEYS: frozenset[str] = frozenset({
    "webhook_url",
    "webhook",
    "slack_webhook",
    "slack_channel",
    "slack_channel_id",
    "channel",
    "channel_id",
    "destination",
    "destination_url",
    "alert_destination",
    "ticket_destination",
    "siem_destination",
    "jira_url",
    "jira_project_key",
    "jira_project",
    "linear_team_id",
    "linear_team",
    "pagerduty_routing_key",
    "pagerduty_service_id",
    "pagerduty_service",
    "splunk_hec_token",
    "splunk_hec_url",
    "datadog_api_key",
    "datadog_app_key",
    "elastic_api_key",
    "elastic_cloud_id",
    "full_name",
    "real_name",
    "display_name",
    "email",
    "username",
    "org_name",
    "organization",
    "repo_name",
    "repository",
    "branch_name",
    "url",
    "hostname",
    "host",
    "token",
    "secret",
    "api_key",
    "password",
    "private_key",
    "cloud_account_id",
    "aws_account_id",
    "iam_principal",
    "source_code",
    "diff",
    "prompt",
    "completion",
    "raw_trace",
    "tool_input",
    "tool_output",
    "terminal_output",
    "raw_payload",
    "provider_payload",
    "file_path",
})

FORBIDDEN_SUBSTRINGS: tuple[str, ...] = (
    "-----begin ",
    "ghp_",
    "github_pat_",
    "sk-ant-",
    "sk-proj-",
    "aws_secret_access_key",
    "api_key=",
    "password=",
    "bearer ey",
    "xoxb-",  # Slack bot token prefix
    "xoxp-",  # Slack user token prefix
)

FAKE_CLAIM_SUBSTRINGS: tuple[str, ...] = (
    "fortune 500",
    "trusted by",
    "guaranteed compliance",
    "soc 2 certified",
    "iso certified",
    "hipaa compliant",
    "in production at",
    "customer revenue",
    "audit approved",
    "breach prevented",
    "prevents breaches",
)

# Destination/identifier patterns that must never appear in raw form.
_DESTINATION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"https?://", re.IGNORECASE),
    re.compile(r"hooks\.slack\.com", re.IGNORECASE),
    re.compile(r"\.atlassian\.net", re.IGNORECASE),
    re.compile(r"\.pagerduty\.com", re.IGNORECASE),
    re.compile(r"\.datadoghq\.com", re.IGNORECASE),
    re.compile(r"arn:aws:iam::\d{12}:", re.IGNORECASE),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
)


@dataclass(frozen=True, slots=True)
class RouterPrivacyViolation:
    file: str
    category: str
    reason_code: str

    def to_public_dict(self) -> dict[str, object]:
        return {"file": self.file, "category": self.category, "reason_code": self.reason_code}


@dataclass(frozen=True, slots=True)
class RouterPrivacyCheck:
    status: str
    files_checked: int
    violation_count: int
    violations: tuple[RouterPrivacyViolation, ...]
    label: str = "local_demo"

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": "1.0",
            "status": self.status,
            "files_checked": self.files_checked,
            "violation_count": self.violation_count,
            "violations": [violation.to_public_dict() for violation in self.violations],
            "label": self.label,
            "privacy": "source-free Evidence Router privacy check; violation categories only",
            "reason_codes": (
                ["ROUTER_PRIVACY_CHECK_PASSED"] if self.status == "passed"
                else ["ROUTER_PRIVACY_VIOLATION"]),
            "limitations": [
                "privacy_check_scans_local_artifact_text_not_live_destinations",
                "violations_record_categories_not_raw_private_values",
            ],
        }


def find_raw_router_keys(payload: object) -> list[str]:
    """Return recursive raw/private keys that must not appear in public artifacts."""
    found: list[str] = []

    def _walk(node: object, prefix: str = "") -> None:
        if isinstance(node, Mapping):
            for key, value in cast("Mapping[object, object]", node).items():
                key_text = str(key)
                dotted = f"{prefix}.{key_text}" if prefix else key_text
                if key_text.lower() in RAW_ROUTER_KEYS:
                    found.append(dotted)
                _walk(value, dotted)
        elif isinstance(node, list):
            for index, value in enumerate(cast("list[object]", node)):
                _walk(value, f"{prefix}[{index}]")

    _walk(payload)
    return found


def assert_router_public_artifact(payload: object, *, source: str) -> None:
    """Reject raw destinations/identifiers/secrets/fake claims before artifacts are persisted."""
    raw_keys = find_raw_router_keys(payload)
    if raw_keys:
        raise ValueError(
            f"{source}: raw Evidence Router/private keys rejected: {', '.join(raw_keys)}")
    forbidden = find_forbidden_keys(payload)
    if forbidden:
        raise ValueError(f"{source}: forbidden private fields: {', '.join(sorted(set(forbidden)))}")
    text = _to_text(payload)
    lowered = text.lower()
    forbidden_substrings = [token for token in FORBIDDEN_SUBSTRINGS if token in lowered]
    if forbidden_substrings:
        raise ValueError(
            f"{source}: forbidden private substring rejected: {', '.join(forbidden_substrings)}")
    fake_claims = [claim for claim in FAKE_CLAIM_SUBSTRINGS if claim in lowered]
    if fake_claims:
        raise ValueError(f"{source}: unsupported public claim rejected: {', '.join(fake_claims)}")
    if any(pattern.search(text) for pattern in _DESTINATION_PATTERNS):
        raise ValueError(f"{source}: raw destination or cloud/IAM identifier rejected")
    if scan_and_redact(text, source).matches:
        raise ValueError(f"{source}: secret-like value rejected")


def check_public_artifact_tree(
    root: Path, *, label: str = "local_demo",
) -> RouterPrivacyCheck:
    """Scan a local Evidence Router artifact tree and return a source-free privacy verdict."""
    resolved_root = root.resolve(strict=False)
    violations: list[RouterPrivacyViolation] = []
    files_checked = 0
    if not root.exists():
        violations.append(RouterPrivacyViolation(
            file=".", category="missing_tree", reason_code="ROUTER_PRIVACY_TREE_MISSING"))
        return _privacy_check(files_checked, violations, label)
    if root.is_symlink():
        violations.append(RouterPrivacyViolation(
            file=".", category="symlink_tree",
            reason_code="ROUTER_PRIVACY_SYMLINK_REJECTED"))
        return _privacy_check(files_checked, violations, label)

    for path in sorted(root.rglob("*")):
        relative = _relative_public_path(resolved_root, path)
        if path.is_symlink():
            violations.append(RouterPrivacyViolation(
                file=relative, category="symlink",
                reason_code="ROUTER_PRIVACY_SYMLINK_REJECTED"))
            continue
        if not path.is_file():
            continue
        resolved = path.resolve(strict=False)
        if not resolved.is_relative_to(resolved_root):
            violations.append(RouterPrivacyViolation(
                file=relative, category="path_escape",
                reason_code="ROUTER_PRIVACY_PATH_ESCAPE_REJECTED"))
            continue
        files_checked += 1
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            violations.append(RouterPrivacyViolation(
                file=relative, category="non_text_artifact",
                reason_code="ROUTER_PRIVACY_NON_TEXT_REJECTED"))
            continue
        for candidate in _artifact_payloads(text):
            try:
                assert_router_public_artifact(candidate, source=relative)
            except ValueError as error:
                violations.append(RouterPrivacyViolation(
                    file=relative, category=_privacy_error_category(str(error)),
                    reason_code="ROUTER_PRIVACY_VIOLATION"))
                break
    return _privacy_check(files_checked, violations, label)


def contained_output_path(root: Path, candidate: Path) -> Path:
    """Resolve an output path that must stay below ``root`` and must not traverse symlinks."""
    resolved_root = root.resolve()
    resolved = candidate.resolve(strict=False)
    if not resolved.is_relative_to(resolved_root):
        raise ValueError(f"{candidate}: path escapes managed Evidence Router root")
    for parent in resolved.parents:
        if parent == resolved_root:
            break
        if parent.exists() and parent.is_symlink():
            raise ValueError(f"{candidate}: symlink parent is not allowed")
    if resolved.exists() and resolved.is_symlink():
        raise ValueError(f"{candidate}: symlink outputs are not allowed")
    return resolved


def _artifact_payloads(text: str) -> list[object]:
    payloads: list[object] = [text]
    with contextlib.suppress(json.JSONDecodeError):
        payloads.append(json.loads(text))
    return payloads


def _to_text(payload: object) -> str:
    if isinstance(payload, str):
        return payload
    return json.dumps(payload, sort_keys=True, default=str)


def _privacy_check(
    files_checked: int, violations: list[RouterPrivacyViolation], label: str,
) -> RouterPrivacyCheck:
    status = "passed" if not violations else "failed"
    return RouterPrivacyCheck(
        status=status,
        files_checked=files_checked,
        violation_count=len(violations),
        violations=tuple(violations),
        label=label,
    )


def _relative_public_path(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return "path_outside_root"


def _privacy_error_category(message: str) -> str:
    lowered = message.lower()
    if "raw evidence router/private keys" in lowered:
        return "raw_private_key"
    if "forbidden private fields" in lowered:
        return "forbidden_private_field"
    if "forbidden private substring" in lowered:
        return "forbidden_private_value"
    if "unsupported public claim" in lowered:
        return "unsupported_public_claim"
    if "raw destination or cloud/iam identifier" in lowered:
        return "raw_destination_or_cloud_id"
    if "secret-like value" in lowered:
        return "secret_like_value"
    return "source_free_guard_failure"
