"""Source-free privacy and overclaim guard for AuditOps public artifacts."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.exchange.common import find_forbidden_keys
from codetrials.risk import scan_and_redact

RAW_AUDITOPS_KEYS: frozenset[str] = frozenset(
    {
        "source_code",
        "diff",
        "patch",
        "prompt",
        "completion",
        "log",
        "logs",
        "tool_argument",
        "tool_arguments",
        "tool_input",
        "tool_output",
        "customer_name",
        "auditor_name",
        "buyer_name",
        "email",
        "questionnaire",
        "questionnaire_text",
        "contract",
        "private_finding",
        "url",
        "private_url",
        "access_token",
        "identity_token",
        "token",
        "secret",
        "private_key",
        "api_key",
        "password",
        "repository",
        "repo_name",
        "file_path",
        "path",
        "customer_data",
    }
)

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
    "xoxb-",
    "xoxp-",
    "spiffe://",
)

PRIVATE_IDENTIFIER_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"https?://", re.IGNORECASE),
    re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
)

OVERCLAIM_SUBSTRINGS: tuple[str, ...] = (
    "certification issued",
    "is certified",
    "are certified",
    "certified by codetrials",
    "accredited testing body",
    "independent audit opinion issued",
    "automated audit opinion",
    "auditor approved",
    "insurance accepted",
    "premium reduction",
    "coverage bound",
    "insurable",
    "soc 2 compliant",
    "iso 42001 certified",
    "aiuc-1 certified",
    "customer testimonial",
    "achieved revenue",
    "production usage",
)


@dataclass(frozen=True, slots=True)
class AuditOpsPrivacyViolation:
    """Source-free privacy violation metadata."""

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
class AuditOpsPrivacyCheck:
    """A public privacy check result with no matched private value."""

    status: str
    files_checked: int
    violation_count: int
    violations: tuple[AuditOpsPrivacyViolation, ...]
    label: str = "fixture"

    def to_public_dict(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "schema_version": "4.6",
            "status": self.status,
            "files_checked": self.files_checked,
            "violation_count": self.violation_count,
            "violations": [violation.to_public_dict() for violation in self.violations],
            "label": self.label,
            "privacy": "source-free AuditOps privacy check; violations omit matched values",
        }
        return payload


def find_raw_auditops_keys(payload: object) -> list[str]:
    """Return dotted paths to raw/private keys forbidden in public artifacts."""

    found: list[str] = []

    def _walk(node: object, prefix: str) -> None:
        if isinstance(node, Mapping):
            for key, value in cast("Mapping[object, object]", node).items():
                key_text = str(key)
                dotted = f"{prefix}.{key_text}" if prefix else key_text
                if key_text.lower() in RAW_AUDITOPS_KEYS:
                    found.append(dotted)
                _walk(value, dotted)
        elif isinstance(node, list):
            for index, value in enumerate(cast("list[object]", node)):
                _walk(value, f"{prefix}[{index}]")

    _walk(payload, "")
    return found


def assert_auditops_public_artifact(payload: object, *, source: str) -> None:
    """Reject private audit data, secrets, and certification/insurance overclaims."""

    raw_keys = find_raw_auditops_keys(payload)
    if raw_keys:
        raise ValueError(f"{source}: raw AuditOps/private keys rejected")
    forbidden = find_forbidden_keys(payload)
    if forbidden:
        raise ValueError(f"{source}: forbidden private fields rejected")
    text = _to_text(payload)
    lowered = text.lower()
    if any(token in lowered for token in FORBIDDEN_SUBSTRINGS):
        raise ValueError(f"{source}: forbidden private substring rejected")
    if any(pattern.search(text) for pattern in PRIVATE_IDENTIFIER_PATTERNS):
        raise ValueError(f"{source}: raw private identifier rejected")
    overclaims = [claim for claim in OVERCLAIM_SUBSTRINGS if claim in lowered]
    if overclaims:
        raise ValueError(f"{source}: unsupported authority/insurance overclaim rejected")
    if scan_and_redact(text, source).matches:
        raise ValueError(f"{source}: secret-like value rejected")


def check_public_artifact_tree(root: Path, *, label: str = "fixture") -> AuditOpsPrivacyCheck:
    """Scan a local AuditOps artifact tree and return a source-free verdict."""

    resolved_root = root.resolve(strict=False)
    violations: list[AuditOpsPrivacyViolation] = []
    files_checked = 0
    if not root.exists():
        violations.append(
            AuditOpsPrivacyViolation(".", "missing_tree", "AUDITOPS_PUBLIC_PRIVACY_VIOLATION")
        )
        return _privacy_check(files_checked, violations, label)
    if root.is_symlink():
        violations.append(AuditOpsPrivacyViolation(".", "symlink", "AUDITOPS_SYMLINK_REJECTED"))
        return _privacy_check(files_checked, violations, label)
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            violations.append(
                AuditOpsPrivacyViolation(
                    _relative_path(resolved_root, path),
                    "symlink",
                    "AUDITOPS_SYMLINK_REJECTED",
                )
            )
            continue
        if not path.is_file() or "private" in path.relative_to(resolved_root).parts:
            continue
        files_checked += 1
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            violations.append(
                AuditOpsPrivacyViolation(
                    _relative_path(resolved_root, path),
                    "binary_public_artifact",
                    "AUDITOPS_PUBLIC_PRIVACY_VIOLATION",
                )
            )
            continue
        try:
            parsed: object = json.loads(text) if path.suffix == ".json" else text
            assert_auditops_public_artifact(parsed, source=_relative_path(resolved_root, path))
        except ValueError:
            violations.append(
                AuditOpsPrivacyViolation(
                    _relative_path(resolved_root, path),
                    "private_or_overclaim_content",
                    "AUDITOPS_PUBLIC_PRIVACY_VIOLATION",
                )
            )
    return _privacy_check(files_checked, violations, label)


def _privacy_check(
    files_checked: int,
    violations: list[AuditOpsPrivacyViolation],
    label: str,
) -> AuditOpsPrivacyCheck:
    return AuditOpsPrivacyCheck(
        status="passed" if not violations else "failed",
        files_checked=files_checked,
        violation_count=len(violations),
        violations=tuple(violations),
        label=label,
    )


def _relative_path(root: Path, path: Path) -> str:
    resolved = path.resolve(strict=False)
    return path.relative_to(root).as_posix() if resolved.is_relative_to(root) else "<outside-root>"


def _to_text(payload: object) -> str:
    if isinstance(payload, str):
        return payload
    return json.dumps(payload, sort_keys=True, default=str)
