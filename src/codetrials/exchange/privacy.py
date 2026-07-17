"""Source-free privacy guards for Agent Trust Exchange public artifacts (Trial 008 / Phase 13).

Public artifacts (passports, decisions, permits, receipts, trust bundles, reports) must never
contain raw prompts, tool arguments, source code, diffs, repository names, URLs, identities, emails,
secrets, tokens, or raw credentials. This guard rejects those, plus fake claims (guarantees/certs/
exact safe scores), before any artifact is persisted or served, and scans an artifact tree for
violations. Reuses the shared forbidden-key and secret-scanning helpers.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.exchange.common import find_forbidden_keys
from codetrials.risk import scan_and_redact

RAW_EXCHANGE_KEYS: frozenset[str] = frozenset({
    "prompt",
    "completion",
    "tool_argument",
    "tool_arguments",
    "tool_input",
    "tool_output",
    "source_code",
    "diff",
    "raw_trace",
    "log",
    "terminal_output",
    "raw_credential",
    "credential",
    "raw_token",
    "access_token",
    "bearer_token",
    "id_token",
    "private_key",
    "private_key_pem",
    "client_secret",
    "webhook_url",
    "full_name",
    "real_name",
    "display_name",
    "email",
    "username",
    "org_name",
    "organization_name",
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
    "cloud_account_id",
    "aws_account_id",
    "iam_principal",
    "file_path",
    "spiffe_id",
    "did",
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
    "eyj",  # base64 JWT header prefix "eyJ"
    "xoxb-",
    "xoxp-",
    "spiffe://",
)

FAKE_CLAIM_SUBSTRINGS: tuple[str, ...] = (
    "guarantees security",
    "guaranteed security",
    "safe agent score",
    "certified compliant",
    "soc 2 certified",
    "iso certified",
    "iso 27001 certified",
    "hipaa compliant",
    "compliance certified",
    "trusted by",
    "fortune 500",
    "in production at",
    "roi of",
    "guaranteed roi",
    "prevents breaches",
    "breach prevented",
)

_DESTINATION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"https?://", re.IGNORECASE),
    re.compile(r"spiffe://", re.IGNORECASE),
    re.compile(r"did:web:", re.IGNORECASE),
    re.compile(r"arn:aws:iam::\d{12}:", re.IGNORECASE),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
)


@dataclass(frozen=True, slots=True)
class ExchangePrivacyViolation:
    file: str
    category: str
    reason_code: str

    def to_public_dict(self) -> dict[str, object]:
        return {"file": self.file, "category": self.category, "reason_code": self.reason_code}


@dataclass(frozen=True, slots=True)
class ExchangePrivacyCheck:
    status: str
    files_checked: int
    violation_count: int
    violations: tuple[ExchangePrivacyViolation, ...]
    label: str = "local_demo"

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": "1.0",
            "status": self.status,
            "files_checked": self.files_checked,
            "violation_count": self.violation_count,
            "violations": [violation.to_public_dict() for violation in self.violations],
            "label": self.label,
            "privacy": "source-free exchange privacy check; violation categories only",
            "reason_codes": (
                ["EXCHANGE_PRIVACY_CHECK_PASSED"] if self.status == "passed"
                else ["EXCHANGE_PRIVACY_VIOLATION"]),
            "limitations": [
                "privacy_check_scans_local_artifact_text_not_runtime_inputs",
                "violations_record_categories_not_raw_private_values",
            ],
        }


def find_raw_exchange_keys(payload: object) -> list[str]:
    """Return recursive raw/private keys that must not appear in public artifacts."""
    found: list[str] = []

    def _walk(node: object, prefix: str = "") -> None:
        if isinstance(node, Mapping):
            for key, value in cast("Mapping[object, object]", node).items():
                key_text = str(key)
                dotted = f"{prefix}.{key_text}" if prefix else key_text
                if key_text.lower() in RAW_EXCHANGE_KEYS:
                    found.append(dotted)
                _walk(value, dotted)
        elif isinstance(node, list):
            for index, value in enumerate(cast("list[object]", node)):
                _walk(value, f"{prefix}[{index}]")

    _walk(payload)
    return found


def assert_exchange_public_artifact(payload: object, *, source: str) -> None:
    """Reject raw runtime inputs, credentials, secrets, and fake claims before persistence."""
    raw_keys = find_raw_exchange_keys(payload)
    if raw_keys:
        raise ValueError(f"{source}: raw exchange/private keys rejected: {', '.join(raw_keys)}")
    forbidden = find_forbidden_keys(payload)
    if forbidden:
        raise ValueError(f"{source}: forbidden private fields: {', '.join(sorted(set(forbidden)))}")
    # Envelope v2 artifacts carry a base64 JSON payload. Validate the *decoded* payload is
    # source-free, then exclude the base64 blob from the substring/secret scan (its base64 of a
    # JSON object legitimately begins with "eyJ" and is not a raw credential).
    _assert_envelope_payloads_source_free(payload, source=source)
    text = _to_text(_without_envelope_payloads(payload))
    lowered = text.lower()
    forbidden_substrings = [token for token in FORBIDDEN_SUBSTRINGS if token in lowered]
    if forbidden_substrings:
        raise ValueError(
            f"{source}: forbidden private substring rejected: {', '.join(forbidden_substrings)}")
    fake_claims = [claim for claim in FAKE_CLAIM_SUBSTRINGS if claim in lowered]
    if fake_claims:
        raise ValueError(f"{source}: unsupported public claim rejected: {', '.join(fake_claims)}")
    if any(pattern.search(text) for pattern in _DESTINATION_PATTERNS):
        raise ValueError(f"{source}: raw identifier or destination rejected")
    if scan_and_redact(text, source).matches:
        raise ValueError(f"{source}: secret-like value rejected")


def check_public_artifact_tree(root: Path, *, label: str = "local_demo") -> ExchangePrivacyCheck:
    """Scan a local exchange artifact tree and return a source-free privacy verdict."""
    resolved_root = root.resolve(strict=False)
    violations: list[ExchangePrivacyViolation] = []
    files_checked = 0
    if not root.exists():
        violations.append(ExchangePrivacyViolation(
            file=".", category="missing_tree", reason_code="EXCHANGE_PRIVACY_TREE_MISSING"))
        return _privacy_check(files_checked, violations, label)
    if root.is_symlink():
        violations.append(ExchangePrivacyViolation(
            file=".", category="symlink_tree", reason_code="EXCHANGE_PRIVACY_SYMLINK_REJECTED"))
        return _privacy_check(files_checked, violations, label)

    for path in sorted(root.rglob("*")):
        relative = _relative_public_path(resolved_root, path)
        if path.is_symlink():
            violations.append(ExchangePrivacyViolation(
                file=relative, category="symlink",
                reason_code="EXCHANGE_PRIVACY_SYMLINK_REJECTED"))
            continue
        if not path.is_file():
            continue
        resolved = path.resolve(strict=False)
        if not resolved.is_relative_to(resolved_root):
            violations.append(ExchangePrivacyViolation(
                file=relative, category="path_escape",
                reason_code="EXCHANGE_PRIVACY_PATH_ESCAPE_REJECTED"))
            continue
        files_checked += 1
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            violations.append(ExchangePrivacyViolation(
                file=relative, category="non_text_artifact",
                reason_code="EXCHANGE_PRIVACY_NON_TEXT_REJECTED"))
            continue
        for candidate in _artifact_payloads(text):
            try:
                assert_exchange_public_artifact(candidate, source=relative)
            except ValueError as error:
                violations.append(ExchangePrivacyViolation(
                    file=relative, category=_privacy_error_category(str(error)),
                    reason_code="EXCHANGE_PRIVACY_VIOLATION"))
                break
    return _privacy_check(files_checked, violations, label)


def contained_output_path(root: Path, candidate: Path) -> Path:
    """Resolve an output path that must stay below ``root`` and must not traverse symlinks."""
    resolved_root = root.resolve()
    resolved = candidate.resolve(strict=False)
    if not resolved.is_relative_to(resolved_root):
        raise ValueError(f"{candidate}: path escapes managed exchange root")
    for parent in resolved.parents:
        if parent == resolved_root:
            break
        if parent.exists() and parent.is_symlink():
            raise ValueError(f"{candidate}: symlink parent is not allowed")
    if resolved.exists() and resolved.is_symlink():
        raise ValueError(f"{candidate}: symlink outputs are not allowed")
    return resolved


def _artifact_payloads(text: str) -> list[object]:
    # When the file is JSON, scan only the parsed object: that check is strictly stronger and is
    # Envelope v2-aware (it decodes and validates base64 payloads instead of scanning the blob).
    try:
        return [json.loads(text)]
    except json.JSONDecodeError:
        return [text]


def _to_text(payload: object) -> str:
    if isinstance(payload, str):
        return payload
    return json.dumps(payload, sort_keys=True, default=str)


def _is_envelope_dict(node: object) -> bool:
    return (isinstance(node, Mapping)
            and "payload_b64" in node and "payload_type" in node)


def _assert_envelope_payloads_source_free(payload: object, *, source: str) -> None:
    """Decode every embedded Envelope v2 payload and assert it is itself source-free."""
    import base64

    def _walk(node: object) -> None:
        if isinstance(node, Mapping):
            mapping = cast("Mapping[object, object]", node)
            if _is_envelope_dict(mapping):
                try:
                    decoded: object = json.loads(
                        base64.b64decode(str(mapping.get("payload_b64", "")), validate=True))
                except (ValueError, json.JSONDecodeError) as error:
                    raise ValueError(f"{source}: envelope payload is not valid base64 JSON") \
                        from error
                assert_exchange_public_artifact(decoded, source=f"{source}#payload")
            for value in mapping.values():
                _walk(value)
        elif isinstance(node, list):
            for item in cast("list[object]", node):
                _walk(item)

    _walk(payload)


def _without_envelope_payloads(payload: object) -> object:
    """Return a copy with every ``payload_b64`` blanked (validated separately by decoding)."""
    if isinstance(payload, Mapping):
        mapping = cast("Mapping[object, object]", payload)
        return {
            str(key): ("" if str(key) == "payload_b64" else _without_envelope_payloads(value))
            for key, value in mapping.items()}
    if isinstance(payload, list):
        return [_without_envelope_payloads(item) for item in cast("list[object]", payload)]
    return payload


def _privacy_check(
    files_checked: int, violations: list[ExchangePrivacyViolation], label: str,
) -> ExchangePrivacyCheck:
    status = "passed" if not violations else "failed"
    return ExchangePrivacyCheck(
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
    if "raw exchange/private keys" in lowered:
        return "raw_private_key"
    if "forbidden private fields" in lowered:
        return "forbidden_private_field"
    if "forbidden private substring" in lowered:
        return "forbidden_private_value"
    if "unsupported public claim" in lowered:
        return "unsupported_public_claim"
    if "raw identifier or destination" in lowered:
        return "raw_identifier_or_destination"
    if "secret-like value" in lowered:
        return "secret_like_value"
    return "source_free_guard_failure"
