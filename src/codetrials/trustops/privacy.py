"""Source-free privacy guard for TrustOps artifacts."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.exchange.common import find_forbidden_keys
from codetrials.risk import scan_and_redact

RAW_TRUSTOPS_KEYS: frozenset[str] = frozenset(
    {
        "source_code",
        "code",
        "diff",
        "patch",
        "prompt",
        "completion",
        "raw_prompt",
        "raw_completion",
        "log",
        "logs",
        "raw_log",
        "tool_argument",
        "tool_arguments",
        "tool_input",
        "tool_output",
        "file_path",
        "path",
        "repository",
        "repo",
        "repo_name",
        "customer",
        "customer_name",
        "buyer",
        "buyer_name",
        "reviewer",
        "reviewer_name",
        "full_name",
        "real_name",
        "email",
        "username",
        "questionnaire_text",
        "questionnaire",
        "contract",
        "contract_text",
        "url",
        "webhook_url",
        "hostname",
        "host",
        "token",
        "secret",
        "api_key",
        "password",
        "private_key",
        "client_secret",
        "credential",
        "raw_credential",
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

PRIVATE_DESTINATION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"https?://", re.IGNORECASE),
    re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE),
    re.compile(r"arn:aws:iam::\d{12}:", re.IGNORECASE),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
)

FAKE_CLAIM_SUBSTRINGS: tuple[str, ...] = (
    "trusted by",
    "fortune 500",
    "in production at",
    "soc 2 certified",
    "iso certified",
    "certified compliant",
    "guarantees approval",
    "guaranteed approval",
    "automatically approved",
    "auditor approved",
    "legal advice",
    "universal safety score",
    "public ranking",
    "revenue achieved",
    "paid customers",
)


@dataclass(frozen=True, slots=True)
class TrustOpsPrivacyViolation:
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
class TrustOpsPrivacyCheck:
    """A public privacy-check result containing no matched secret/private value."""

    status: str
    files_checked: int
    violation_count: int
    violations: tuple[TrustOpsPrivacyViolation, ...]
    label: str = "local_demo"

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": "4.5",
            "status": self.status,
            "files_checked": self.files_checked,
            "violation_count": self.violation_count,
            "violations": [violation.to_public_dict() for violation in self.violations],
            "label": self.label,
            "privacy": "source-free TrustOps privacy check; violations omit matched values",
            "reason_codes": (
                ["TRUSTOPS_PUBLIC_PRIVACY_CHECK_PASSED"]
                if self.status == "passed"
                else ["TRUSTOPS_PUBLIC_PRIVACY_VIOLATION"]
            ),
        }


def find_raw_trustops_keys(payload: object) -> list[str]:
    """Return dotted paths to raw/private keys disallowed in public TrustOps artifacts."""

    found: list[str] = []

    def _walk(node: object, prefix: str) -> None:
        if isinstance(node, Mapping):
            for key, value in cast("Mapping[object, object]", node).items():
                key_text = str(key)
                dotted = f"{prefix}.{key_text}" if prefix else key_text
                if key_text.lower() in RAW_TRUSTOPS_KEYS:
                    found.append(dotted)
                _walk(value, dotted)
        elif isinstance(node, list):
            for index, value in enumerate(cast("list[object]", node)):
                _walk(value, f"{prefix}[{index}]")

    _walk(payload, "")
    return found


def assert_trustops_public_artifact(payload: object, *, source: str) -> None:
    """Reject public TrustOps artifacts that contain private/raw data or unsupported claims."""

    raw_keys = find_raw_trustops_keys(payload)
    if raw_keys:
        raise ValueError(f"{source}: raw TrustOps/private keys rejected: {', '.join(raw_keys)}")
    forbidden = find_forbidden_keys(payload)
    if forbidden:
        raise ValueError(f"{source}: forbidden private fields rejected")
    text = _to_text(payload)
    lowered = text.lower()
    substrings = [item for item in FORBIDDEN_SUBSTRINGS if item in lowered]
    if substrings:
        raise ValueError(f"{source}: forbidden private substring rejected")
    fake_claims = [claim for claim in FAKE_CLAIM_SUBSTRINGS if claim in lowered]
    if fake_claims:
        raise ValueError(f"{source}: unsupported public claim rejected: {', '.join(fake_claims)}")
    if any(pattern.search(text) for pattern in PRIVATE_DESTINATION_PATTERNS):
        raise ValueError(f"{source}: raw destination or contact identifier rejected")
    if scan_and_redact(text, source).matches:
        raise ValueError(f"{source}: secret-like value rejected")


def check_public_artifact_tree(root: Path, *, label: str = "local_demo") -> TrustOpsPrivacyCheck:
    """Scan a managed public artifact tree and return a source-free verdict."""

    resolved_root = root.resolve(strict=False)
    violations: list[TrustOpsPrivacyViolation] = []
    files_checked = 0
    if not root.exists():
        violations.append(
            TrustOpsPrivacyViolation(
                file=".",
                category="missing_tree",
                reason_code="TRUSTOPS_PUBLIC_TREE_MISSING",
            )
        )
        return _privacy_check(files_checked, violations, label)
    if root.is_symlink():
        violations.append(
            TrustOpsPrivacyViolation(
                file=".",
                category="symlink_tree",
                reason_code="TRUSTOPS_SYMLINK_REJECTED",
            )
        )
        return _privacy_check(files_checked, violations, label)

    for path in sorted(root.rglob("*")):
        relative = _relative_public_path(resolved_root, path)
        if path.is_symlink():
            violations.append(
                TrustOpsPrivacyViolation(
                    file=relative,
                    category="symlink",
                    reason_code="TRUSTOPS_SYMLINK_REJECTED",
                )
            )
            continue
        if not path.is_file():
            continue
        if "private" in path.relative_to(resolved_root).parts:
            continue
        files_checked += 1
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            violations.append(
                TrustOpsPrivacyViolation(
                    file=relative,
                    category="binary_public_artifact",
                    reason_code="TRUSTOPS_PUBLIC_PRIVACY_VIOLATION",
                )
            )
            continue
        try:
            parsed: object = json.loads(text) if path.suffix == ".json" else text
            assert_trustops_public_artifact(parsed, source=relative)
        except ValueError:
            violations.append(
                TrustOpsPrivacyViolation(
                    file=relative,
                    category="private_or_unsupported_content",
                    reason_code="TRUSTOPS_PUBLIC_PRIVACY_VIOLATION",
                )
            )
    return _privacy_check(files_checked, violations, label)


def _privacy_check(
    files_checked: int,
    violations: list[TrustOpsPrivacyViolation],
    label: str,
) -> TrustOpsPrivacyCheck:
    return TrustOpsPrivacyCheck(
        status="passed" if not violations else "failed",
        files_checked=files_checked,
        violation_count=len(violations),
        violations=tuple(violations),
        label=label,
    )


def _relative_public_path(root: Path, path: Path) -> str:
    resolved = path.resolve(strict=False)
    if not resolved.is_relative_to(root):
        return "<outside-managed-root>"
    return path.relative_to(root).as_posix()


def _to_text(payload: object) -> str:
    if isinstance(payload, str):
        return payload
    return json.dumps(payload, sort_keys=True, default=str)

