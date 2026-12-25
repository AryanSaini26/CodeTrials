"""Source-free privacy and regulated-activity guard for underwriting artifacts."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.exchange.common import find_forbidden_keys
from codetrials.risk import scan_and_redact

RAW_UNDERWRITING_KEYS: frozenset[str] = frozenset(
    {
        "source_code",
        "diff",
        "patch",
        "prompt",
        "completion",
        "log",
        "logs",
        "tool_input",
        "tool_output",
        "terminal_log",
        "file_path",
        "path",
        "repository",
        "repo_name",
        "company_name",
        "policyholder_name",
        "insurer_name",
        "broker_name",
        "mga_name",
        "reinsurer_name",
        "person_name",
        "email",
        "url",
        "private_url",
        "ip_address",
        "access_token",
        "identity_token",
        "token",
        "secret",
        "private_key",
        "api_key",
        "password",
        "policy_document",
        "coverage_terms",
        "exact_premium",
        "exact_reserve",
        "exact_private_loss",
        "claims_correspondence",
        "legal_advice",
        "customer_data",
        "contract",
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
    re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
)

REGULATED_ACTIVITY_SUBSTRINGS: tuple[str, ...] = (
    "quote coverage",
    "quotes coverage",
    "coverage quote",
    "bind coverage",
    "binds coverage",
    "coverage bound",
    "price premiums",
    "prices premiums",
    "premium calculated",
    "premium reduction",
    "guarantees insurability",
    "guaranteed insurability",
    "makes claims decisions",
    "claims decision",
    "recommends coverage",
    "coverage recommendation",
    "acts as a broker",
    "acts as an insurer",
    "acts as an mga",
    "actuarial opinion",
    "regulatory approval",
    "underwriting approved",
    "automatic decline",
    "automatic cancellation",
)


@dataclass(frozen=True, slots=True)
class UnderwritingPrivacyViolation:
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
class UnderwritingPrivacyCheck:
    """A public privacy check result with no matched private value."""

    status: str
    files_checked: int
    violation_count: int
    violations: tuple[UnderwritingPrivacyViolation, ...]
    label: str = "fixture"

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": "4.7",
            "status": self.status,
            "files_checked": self.files_checked,
            "violation_count": self.violation_count,
            "violations": [violation.to_public_dict() for violation in self.violations],
            "label": self.label,
            "privacy": "source-free underwriting privacy check; violations omit matched values",
        }


def find_raw_underwriting_keys(payload: object) -> list[str]:
    """Return dotted paths to raw/private keys forbidden in public artifacts."""

    found: list[str] = []

    def _walk(node: object, prefix: str) -> None:
        if isinstance(node, Mapping):
            for key, value in cast("Mapping[object, object]", node).items():
                key_text = str(key)
                dotted = f"{prefix}.{key_text}" if prefix else key_text
                if key_text.lower() in RAW_UNDERWRITING_KEYS:
                    found.append(dotted)
                _walk(value, dotted)
        elif isinstance(node, list):
            for index, value in enumerate(cast("list[object]", node)):
                _walk(value, f"{prefix}[{index}]")

    _walk(payload, "")
    return found


def assert_underwriting_public_artifact(payload: object, *, source: str) -> None:
    """Reject private data, secrets, and regulated insurance-activity claims."""

    raw_keys = find_raw_underwriting_keys(payload)
    if raw_keys:
        raise ValueError(f"{source}: raw underwriting/private keys rejected")
    forbidden = find_forbidden_keys(payload)
    if forbidden:
        raise ValueError(f"{source}: forbidden private fields rejected")
    text = _to_text(payload)
    lowered = text.lower()
    if any(token in lowered for token in FORBIDDEN_SUBSTRINGS):
        raise ValueError(f"{source}: forbidden private substring rejected")
    if any(pattern.search(text) for pattern in PRIVATE_IDENTIFIER_PATTERNS):
        raise ValueError(f"{source}: raw private identifier rejected")
    overclaims = [claim for claim in REGULATED_ACTIVITY_SUBSTRINGS if claim in lowered]
    if overclaims:
        raise ValueError(f"{source}: regulated insurance activity rejected")
    if scan_and_redact(text, source).matches:
        raise ValueError(f"{source}: secret-like value rejected")


def check_underwriting_public_artifact_tree(
    root: Path,
    *,
    label: str = "fixture",
) -> UnderwritingPrivacyCheck:
    """Scan a local underwriting public artifact tree and return a source-free verdict."""

    resolved_root = root.resolve(strict=False)
    violations: list[UnderwritingPrivacyViolation] = []
    files_checked = 0
    if not root.exists():
        violations.append(
            UnderwritingPrivacyViolation(
                ".",
                "missing_tree",
                "UNDERWRITING_PUBLIC_PRIVACY_VIOLATION",
            )
        )
        return _privacy_check(files_checked, violations, label)
    if root.is_symlink():
        violations.append(
            UnderwritingPrivacyViolation(".", "symlink", "UNDERWRITING_PUBLIC_PRIVACY_VIOLATION")
        )
        return _privacy_check(files_checked, violations, label)
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            violations.append(
                UnderwritingPrivacyViolation(
                    _relative_path(resolved_root, path),
                    "symlink",
                    "UNDERWRITING_PUBLIC_PRIVACY_VIOLATION",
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
                UnderwritingPrivacyViolation(
                    _relative_path(resolved_root, path),
                    "binary_public_artifact",
                    "UNDERWRITING_PUBLIC_PRIVACY_VIOLATION",
                )
            )
            continue
        try:
            parsed: object = json.loads(text) if path.suffix == ".json" else text
            assert_underwriting_public_artifact(
                parsed,
                source=_relative_path(resolved_root, path),
            )
        except ValueError:
            violations.append(
                UnderwritingPrivacyViolation(
                    _relative_path(resolved_root, path),
                    "private_or_regulated_activity_content",
                    "UNDERWRITING_PUBLIC_PRIVACY_VIOLATION",
                )
            )
    return _privacy_check(files_checked, violations, label)


def _privacy_check(
    files_checked: int,
    violations: list[UnderwritingPrivacyViolation],
    label: str,
) -> UnderwritingPrivacyCheck:
    return UnderwritingPrivacyCheck(
        status="passed" if not violations else "failed",
        files_checked=files_checked,
        violation_count=len(violations),
        violations=tuple(violations),
        label=label,
    )


def _relative_path(root: Path, path: Path) -> str:
    try:
        return path.resolve(strict=False).relative_to(root).as_posix()
    except ValueError:
        return "<outside-root>"


def _to_text(payload: object) -> str:
    try:
        return json.dumps(payload, sort_keys=True)
    except TypeError:
        return str(payload)
