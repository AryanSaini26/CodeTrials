"""Source-free public-artifact privacy controls for Operational Twins."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.exchange.common import find_forbidden_keys
from codetrials.risk import scan_and_redact

PRIVATE_KEYS = frozenset({
    "source_code",
    "prompt",
    "completion",
    "tool_arguments",
    "tool_outputs",
    "raw_logs",
    "raw_http_body",
    "raw_database_value",
    "raw_queue_message",
    "file_path",
    "repository_name",
    "customer_name",
    "person_name",
    "email_address",
    "private_url",
    "internal_hostname",
    "token",
    "secret",
    "private_key",
    "customer_data",
    "exact_financial_value",
    "infrastructure_identifier",
})


@dataclass(frozen=True, slots=True)
class PrivacyCheck:
    status: str
    files_checked: int
    violations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": "5.0",
            "status": self.status,
            "files_checked": self.files_checked,
            "violation_count": len(self.violations),
            "violations": list(self.violations),
            "privacy": "source-free Twin result; matched private values are never included",
        }


def find_private_keys(payload: object) -> list[str]:
    found: list[str] = []

    def walk(node: object, prefix: str) -> None:
        if isinstance(node, Mapping):
            for key, value in cast("Mapping[object, object]", node).items():
                dotted = f"{prefix}.{key}" if prefix else str(key)
                if str(key).lower() in PRIVATE_KEYS:
                    found.append(dotted)
                walk(value, dotted)
        elif isinstance(node, list):
            for index, value in enumerate(cast("list[object]", node)):
                walk(value, f"{prefix}[{index}]")

    walk(payload, "")
    return found


def assert_public_artifact(payload: object, *, source: str) -> None:
    if find_private_keys(payload) or find_forbidden_keys(payload):
        raise ValueError(f"{source}: private fields rejected")
    text = json.dumps(payload, sort_keys=True, default=str)
    if scan_and_redact(text, source).matches:
        raise ValueError(f"{source}: secret-like value rejected")


def check_public_tree(root: Path) -> PrivacyCheck:
    if not root.exists() or root.is_symlink():
        return PrivacyCheck("failed", 0, ("invalid_or_missing_tree",))
    resolved = root.resolve()
    violations: list[str] = []
    checked = 0
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if "private" in relative.parts:
            continue
        if path.is_symlink():
            violations.append(f"{relative.as_posix()}:symlink")
            continue
        if not path.is_file():
            continue
        checked += 1
        try:
            text = path.read_text(encoding="utf-8")
            if path.suffix == ".jsonl":
                payload: object = [json.loads(line) for line in text.splitlines() if line.strip()]
            else:
                payload = json.loads(text) if path.suffix == ".json" else text
            assert_public_artifact(payload, source=relative.as_posix())
        except (UnicodeDecodeError, ValueError, json.JSONDecodeError):
            violations.append(f"{relative.as_posix()}:private_content")
        if not path.resolve().is_relative_to(resolved):
            violations.append(f"{relative.as_posix()}:path_escape")
    return PrivacyCheck("passed" if not violations else "failed", checked, tuple(violations))
