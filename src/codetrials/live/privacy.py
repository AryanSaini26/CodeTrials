"""Privacy and safety guards for v3.4 live public artifacts."""

from __future__ import annotations

import json
import os
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from codetrials.change.common import find_forbidden_keys
from codetrials.risk import scan_and_redact

RAW_GITHUB_PAYLOAD_KEYS: frozenset[str] = frozenset({
    "body",
    "raw_body",
    "raw_payload",
    "raw_headers",
    "raw_event",
    "raw_github_payload",
    "raw_diff",
    "diff",
    "patch",
    "source_code",
    "prompt",
    "completion",
    "raw_log",
    "terminal_output",
    "email",
    "repo_name",
    "clone_url",
    "html_url",
    "full_name",
    "login",
    "private_comment",
})

FORBIDDEN_SUBSTRINGS: tuple[str, ...] = (
    "-----begin ",
    "ghp_",
    "github_pat_",
    "sk-ant-",
    "sk-proj-",
    "xoxb-",
    "aws_secret_access_key",
    "api_key=",
    "password=",
    "session_token=",
    "raw_diff",
    "source_code",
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

SECRET_ENV_NAME_HINTS: tuple[str, ...] = (
    "TOKEN",
    "SECRET",
    "PASSWORD",
    "PRIVATE_KEY",
    "WEBHOOK_SECRET",
    "API_KEY",
)


def assert_live_public_artifact(
    payload: object,
    *,
    source: str,
    environ: Mapping[str, str] | None = None,
) -> None:
    """Reject raw/private/fake-claim material before a live public artifact is persisted."""

    raw_keys = find_raw_github_payload_keys(payload)
    if raw_keys:
        raise ValueError(
            f"{source}: raw GitHub/private payload keys rejected: {', '.join(raw_keys)}"
        )
    forbidden = find_forbidden_keys(payload)
    if forbidden:
        raise ValueError(f"{source}: forbidden private fields: {', '.join(sorted(set(forbidden)))}")
    text = _to_text(payload)
    assert_no_secret_env_values(text, source=source, environ=environ)
    lowered = text.lower()
    forbidden_substrings = [token for token in FORBIDDEN_SUBSTRINGS if token in lowered]
    if forbidden_substrings:
        raise ValueError(
            f"{source}: forbidden private substring rejected: {', '.join(forbidden_substrings)}"
        )
    fake_claims = [claim for claim in FAKE_CLAIM_SUBSTRINGS if claim in lowered]
    if fake_claims:
        raise ValueError(f"{source}: unsupported public claim rejected: {', '.join(fake_claims)}")
    if scan_and_redact(text, source).matches:
        raise ValueError(f"{source}: secret-like value rejected")


def find_raw_github_payload_keys(payload: object) -> list[str]:
    """Return recursive raw GitHub/private payload keys that must not be persisted."""

    found: list[str] = []

    def _walk(node: object, prefix: str = "") -> None:
        if isinstance(node, dict):
            for key, value in cast("dict[object, object]", node).items():
                text = str(key)
                dotted = f"{prefix}.{text}" if prefix else text
                if text.lower() in RAW_GITHUB_PAYLOAD_KEYS:
                    found.append(dotted)
                _walk(value, dotted)
        elif isinstance(node, list):
            for index, value in enumerate(cast("list[object]", node)):
                _walk(value, f"{prefix}[{index}]")

    _walk(payload)
    return found


def assert_no_secret_env_values(
    text: str,
    *,
    source: str,
    environ: Mapping[str, str] | None = None,
) -> None:
    """Reject actual secret-like environment values while allowing environment variable names."""

    active = environ if environ is not None else os.environ
    for name, value in active.items():
        if not value or len(value) < 8:
            continue
        if not any(hint in name.upper() for hint in SECRET_ENV_NAME_HINTS):
            continue
        if value in text:
            raise ValueError(f"{source}: secret environment value rejected for {name}")


def contained_output_path(root: Path, candidate: Path) -> Path:
    """Resolve an output path that must stay below ``root`` and must not traverse symlinks."""

    resolved_root = root.resolve()
    resolved = candidate.resolve(strict=False)
    if not resolved.is_relative_to(resolved_root):
        raise ValueError(f"{candidate}: path escapes managed live root")
    current = resolved
    existing_parts: list[Path] = []
    while not current.exists() and current != current.parent:
        existing_parts.append(current)
        current = current.parent
    if current.exists() and current.is_symlink():
        raise ValueError(f"{candidate}: symlink outputs are not allowed")
    for parent in resolved.parents:
        if parent == resolved_root:
            break
        if parent.exists() and parent.is_symlink():
            raise ValueError(f"{candidate}: symlink parent is not allowed")
    return resolved


def _to_text(payload: object) -> str:
    if isinstance(payload, str):
        return payload
    return json.dumps(payload, sort_keys=True, default=str)
