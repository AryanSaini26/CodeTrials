"""Source-free privacy guards for MCP Trust public artifacts."""

from __future__ import annotations

import json
from collections.abc import Mapping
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
