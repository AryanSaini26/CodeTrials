"""Source-free privacy guards for Assurance Contract artifacts (Trial 051).

Rejects raw source, diffs, prompts, logs, paths, URLs, names, emails, customer identifiers, secrets,
tokens, private keys, raw scanner payloads, fake customer/revenue/compliance/ROI claims, and
compliance-certification claims before any artifact is persisted or served, and scans an artifact
tree for violations. Reuses the shared forbidden-key and secret-scanning helpers.
"""

from __future__ import annotations

import contextlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.contracts.common import find_forbidden_keys
from codetrials.risk import scan_and_redact

RAW_CONTRACT_KEYS: frozenset[str] = frozenset({
    "source_code",
    "diff",
    "prompt",
    "completion",
    "raw_trace",
    "log",
    "tool_input",
    "tool_output",
    "terminal_output",
    "scanner_payload",
    "raw_scanner_payload",
    "provider_payload",
    "raw_payload",
    "review_note",
    "note",
    "full_name",
    "real_name",
    "display_name",
    "employee_name",
    "customer_name",
    "customer",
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
    "webhook_url",
    "token",
    "secret",
    "api_key",
    "password",
    "private_key",
    "cloud_account_id",
    "aws_account_id",
    "iam_principal",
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
    "xoxb-",
    "xoxp-",
)

FAKE_CLAIM_SUBSTRINGS: tuple[str, ...] = (
    "guarantees security",
    "guaranteed security",
    "certified compliant",
    "soc 2 certified",
    "iso certified",
    "iso 27001 certified",
    "hipaa compliant",
    "automatically fixes all issues",
    "replaces siem",
    "replaces iam",
    "production-proven",
    "production proven",
    "customer-validated",
    "customer validated",
    "trusted by",
    "fortune 500",
    "in production at",
    "roi of",
    "guaranteed roi",
    "saved $",
    "increased revenue",
    "incident prevented",
    "prevents breaches",
    "breach prevented",
)

_DESTINATION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"https?://", re.IGNORECASE),
    re.compile(r"hooks\.slack\.com", re.IGNORECASE),
    re.compile(r"\.atlassian\.net", re.IGNORECASE),
    re.compile(r"arn:aws:iam::\d{12}:", re.IGNORECASE),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
)


@dataclass(frozen=True, slots=True)
class ContractPrivacyViolation:
    file: str
    category: str
    reason_code: str

    def to_public_dict(self) -> dict[str, object]:
        return {"file": self.file, "category": self.category, "reason_code": self.reason_code}


@dataclass(frozen=True, slots=True)
class ContractPrivacyCheck:
    status: str
    files_checked: int
    violation_count: int
    violations: tuple[ContractPrivacyViolation, ...]
    label: str = "local_demo"

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": "1.0",
            "status": self.status,
            "files_checked": self.files_checked,
            "violation_count": self.violation_count,
            "violations": [violation.to_public_dict() for violation in self.violations],
            "label": self.label,
            "privacy": "source-free contract privacy check; violation categories only",
            "reason_codes": (
                ["CONTRACT_PRIVACY_CHECK_PASSED"] if self.status == "passed"
                else ["CONTRACT_PRIVACY_VIOLATION"]),
            "limitations": [
                "privacy_check_scans_local_artifact_text_not_live_systems",
                "violations_record_categories_not_raw_private_values",
            ],
        }


def find_raw_contract_keys(payload: object) -> list[str]:
    """Return recursive raw/private keys that must not appear in public artifacts."""
    found: list[str] = []

    def _walk(node: object, prefix: str = "") -> None:
        if isinstance(node, Mapping):
            for key, value in cast("Mapping[object, object]", node).items():
                key_text = str(key)
                dotted = f"{prefix}.{key_text}" if prefix else key_text
                if key_text.lower() in RAW_CONTRACT_KEYS:
                    found.append(dotted)
                _walk(value, dotted)
        elif isinstance(node, list):
            for index, value in enumerate(cast("list[object]", node)):
                _walk(value, f"{prefix}[{index}]")

    _walk(payload)
    return found


def assert_contract_public_artifact(payload: object, *, source: str) -> None:
    """Reject raw/private content, secrets, and fake claims before artifacts are persisted."""
    raw_keys = find_raw_contract_keys(payload)
    if raw_keys:
        raise ValueError(f"{source}: raw contract/private keys rejected: {', '.join(raw_keys)}")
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


def check_public_artifact_tree(root: Path, *, label: str = "local_demo") -> ContractPrivacyCheck:
    """Scan a local contract artifact tree and return a source-free privacy verdict."""
    resolved_root = root.resolve(strict=False)
    violations: list[ContractPrivacyViolation] = []
    files_checked = 0
    if not root.exists():
        violations.append(ContractPrivacyViolation(
            file=".", category="missing_tree", reason_code="CONTRACT_PRIVACY_TREE_MISSING"))
        return _privacy_check(files_checked, violations, label)
    if root.is_symlink():
        violations.append(ContractPrivacyViolation(
            file=".", category="symlink_tree", reason_code="CONTRACT_PRIVACY_SYMLINK_REJECTED"))
        return _privacy_check(files_checked, violations, label)

    for path in sorted(root.rglob("*")):
        relative = _relative_public_path(resolved_root, path)
        if path.is_symlink():
            violations.append(ContractPrivacyViolation(
                file=relative, category="symlink",
                reason_code="CONTRACT_PRIVACY_SYMLINK_REJECTED"))
            continue
        if not path.is_file():
            continue
        resolved = path.resolve(strict=False)
        if not resolved.is_relative_to(resolved_root):
            violations.append(ContractPrivacyViolation(
                file=relative, category="path_escape",
                reason_code="CONTRACT_PRIVACY_PATH_ESCAPE_REJECTED"))
            continue
        files_checked += 1
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            violations.append(ContractPrivacyViolation(
                file=relative, category="non_text_artifact",
                reason_code="CONTRACT_PRIVACY_NON_TEXT_REJECTED"))
            continue
        for candidate in _artifact_payloads(text):
            try:
                assert_contract_public_artifact(candidate, source=relative)
            except ValueError as error:
                violations.append(ContractPrivacyViolation(
                    file=relative, category=_privacy_error_category(str(error)),
                    reason_code="CONTRACT_PRIVACY_VIOLATION"))
                break
    return _privacy_check(files_checked, violations, label)


def contained_output_path(root: Path, candidate: Path) -> Path:
    """Resolve an output path that must stay below ``root`` and must not traverse symlinks."""
    resolved_root = root.resolve()
    resolved = candidate.resolve(strict=False)
    if not resolved.is_relative_to(resolved_root):
        raise ValueError(f"{candidate}: path escapes managed contracts root")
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
    files_checked: int, violations: list[ContractPrivacyViolation], label: str,
) -> ContractPrivacyCheck:
    status = "passed" if not violations else "failed"
    return ContractPrivacyCheck(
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
    if "raw contract/private keys" in lowered:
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
