"""Source-free privacy guards for MCP Trust public artifacts."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.change.common import find_forbidden_keys
from codetrials.risk import scan_and_redact

RAW_MCP_KEYS: frozenset[str] = frozenset({
    "description",
    "tool_description",
    "raw_description",
    "raw_tool_description",
    "tool_parameters",
    "raw_parameters",
    "mcp_message",
    "raw_mcp_message",
    "prompt",
    "completion",
    "tool_output",
    "raw_tool_output",
    "trace",
    "log",
    "url",
    "server_url",
    "hostname",
    "host",
    "email",
    "username",
    "token",
    "secret",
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
    "raw tool description",
    "raw mcp message",
    "raw tool output",
)

FAKE_CLAIM_SUBSTRINGS: tuple[str, ...] = (
    "fortune 500",
    "trusted by",
    "guaranteed compliance",
    "soc 2 certified",
    "hipaa compliant",
    "in production at",
    "customer revenue",
)


@dataclass(frozen=True, slots=True)
class McpTrustPrivacyViolation:
    """A source-free privacy violation summary."""

    file: str
    category: str
    reason_code: str

    def to_public_dict(self) -> dict[str, object]:
        return {
            "file": self.file,
            "category": self.category,
            "reason_code": self.reason_code,
        }


@dataclass(frozen=True, slots=True)
class McpTrustPrivacyCheck:
    """Source-free privacy check result for MCP Trust artifacts."""

    status: str
    files_checked: int
    violation_count: int
    violations: tuple[McpTrustPrivacyViolation, ...]
    label: str = "local"

    def to_public_dict(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "schema_version": "3.5",
            "status": self.status,
            "files_checked": self.files_checked,
            "violation_count": self.violation_count,
            "violations": [violation.to_public_dict() for violation in self.violations],
            "label": self.label,
            "privacy": "source-free MCP Trust privacy check; violation categories only",
            "reason_codes": (
                ["MCP_PRIVACY_CHECK_PASSED"]
                if self.status == "passed"
                else ["MCP_PRIVACY_CHECK_FAILED"]
            ),
            "limitations": [
                "privacy_check_scans_local_artifact_text_not_live_mcp_servers",
                "violations_record_categories_not_raw_private_values",
            ],
        }
        assert_mcp_public_artifact(payload, source="mcp-trust-privacy-check.json")
        return payload


def assert_mcp_public_artifact(payload: object, *, source: str) -> None:
    """Reject raw/private/fake-claim material before MCP Trust artifacts are persisted."""

    raw_keys = find_raw_mcp_keys(payload)
    if raw_keys:
        raise ValueError(f"{source}: raw MCP/private keys rejected: {', '.join(raw_keys)}")
    forbidden = find_forbidden_keys(payload)
    if forbidden:
        raise ValueError(f"{source}: forbidden private fields: {', '.join(sorted(set(forbidden)))}")
    text = _to_text(payload)
    lowered = text.lower()
    forbidden_substrings = [token for token in FORBIDDEN_SUBSTRINGS if token in lowered]
    if forbidden_substrings:
        raise ValueError(
            f"{source}: forbidden private substring rejected: "
            f"{', '.join(forbidden_substrings)}"
        )
    fake_claims = [claim for claim in FAKE_CLAIM_SUBSTRINGS if claim in lowered]
    if fake_claims:
        raise ValueError(f"{source}: unsupported public claim rejected: {', '.join(fake_claims)}")
    if scan_and_redact(text, source).matches:
        raise ValueError(f"{source}: secret-like value rejected")


def check_public_artifact_tree(root: Path, *, label: str = "local") -> McpTrustPrivacyCheck:
    """Scan a local MCP Trust artifact tree and return a source-free privacy verdict."""

    resolved_root = root.resolve(strict=False)
    violations: list[McpTrustPrivacyViolation] = []
    files_checked = 0
    if not root.exists():
        violations.append(
            McpTrustPrivacyViolation(
                file=".",
                category="missing_tree",
                reason_code="MCP_PRIVACY_TREE_MISSING",
            )
        )
        return _privacy_check(files_checked, violations, label)
    if root.is_symlink():
        violations.append(
            McpTrustPrivacyViolation(
                file=".",
                category="symlink_tree",
                reason_code="MCP_PRIVACY_SYMLINK_REJECTED",
            )
        )
        return _privacy_check(files_checked, violations, label)

    for path in sorted(root.rglob("*")):
        relative = _relative_public_path(resolved_root, path)
        if path.is_symlink():
            violations.append(
                McpTrustPrivacyViolation(
                    file=relative,
                    category="symlink",
                    reason_code="MCP_PRIVACY_SYMLINK_REJECTED",
                )
            )
            continue
        if not path.is_file():
            continue
        resolved = path.resolve(strict=False)
        if not resolved.is_relative_to(resolved_root):
            violations.append(
                McpTrustPrivacyViolation(
                    file=relative,
                    category="path_escape",
                    reason_code="MCP_PRIVACY_PATH_ESCAPE_REJECTED",
                )
            )
            continue
        files_checked += 1
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            violations.append(
                McpTrustPrivacyViolation(
                    file=relative,
                    category="non_text_artifact",
                    reason_code="MCP_PRIVACY_NON_TEXT_REJECTED",
                )
            )
            continue
        try:
            assert_mcp_public_artifact(text, source=relative)
        except ValueError as error:
            violations.append(
                McpTrustPrivacyViolation(
                    file=relative,
                    category=_privacy_error_category(str(error)),
                    reason_code="MCP_PRIVACY_PUBLIC_GUARD_REJECTED",
                )
            )
            continue
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            continue
        try:
            assert_mcp_public_artifact(parsed, source=relative)
        except ValueError as error:
            violations.append(
                McpTrustPrivacyViolation(
                    file=relative,
                    category=_privacy_error_category(str(error)),
                    reason_code="MCP_PRIVACY_PUBLIC_GUARD_REJECTED",
                )
            )
    return _privacy_check(files_checked, violations, label)


def find_raw_mcp_keys(payload: object) -> list[str]:
    """Return recursive raw/private MCP keys that must not appear in public artifacts."""

    found: list[str] = []

    def _walk(node: object, prefix: str = "") -> None:
        if isinstance(node, Mapping):
            for key, value in cast("Mapping[object, object]", node).items():
                key_text = str(key)
                dotted = f"{prefix}.{key_text}" if prefix else key_text
                if key_text.lower() in RAW_MCP_KEYS:
                    found.append(dotted)
                _walk(value, dotted)
        elif isinstance(node, list):
            for index, value in enumerate(cast("list[object]", node)):
                _walk(value, f"{prefix}[{index}]")

    _walk(payload)
    return found


def contained_output_path(root: Path, candidate: Path) -> Path:
    """Resolve an output path that must stay below ``root`` and must not traverse symlinks."""

    resolved_root = root.resolve()
    resolved = candidate.resolve(strict=False)
    if not resolved.is_relative_to(resolved_root):
        raise ValueError(f"{candidate}: path escapes managed MCP Trust root")
    for parent in resolved.parents:
        if parent == resolved_root:
            break
        if parent.exists() and parent.is_symlink():
            raise ValueError(f"{candidate}: symlink parent is not allowed")
    if resolved.exists() and resolved.is_symlink():
        raise ValueError(f"{candidate}: symlink outputs are not allowed")
    return resolved


def _to_text(payload: object) -> str:
    if isinstance(payload, str):
        return payload
    return json.dumps(payload, sort_keys=True, default=str)


def _privacy_check(
    files_checked: int,
    violations: list[McpTrustPrivacyViolation],
    label: str,
) -> McpTrustPrivacyCheck:
    status = "passed" if not violations else "failed"
    check = McpTrustPrivacyCheck(
        status=status,
        files_checked=files_checked,
        violation_count=len(violations),
        violations=tuple(violations),
        label=label,
    )
    check.to_public_dict()
    return check


def _relative_public_path(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return "path_outside_root"


def _privacy_error_category(message: str) -> str:
    lowered = message.lower()
    if "raw mcp/private keys" in lowered:
        return "raw_private_key"
    if "forbidden private fields" in lowered:
        return "forbidden_private_field"
    if "forbidden private substring" in lowered:
        return "forbidden_private_value"
    if "unsupported public claim" in lowered:
        return "unsupported_public_claim"
    if "secret-like value" in lowered:
        return "secret_like_value"
    return "source_free_guard_failure"
