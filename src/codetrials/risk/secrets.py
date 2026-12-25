# ruff: noqa: E501
"""Regex-first secret detection that never returns matched values."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SecretMatch:
    kind: str
    source: str


@dataclass(frozen=True, slots=True)
class SanitizedText:
    text: str
    matches: tuple[SecretMatch, ...]


_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("aws_access_key", re.compile(r"(?:AKIA|ASIA)[0-9A-Z]{16}")),
    ("github_token", re.compile(r"(?:ghp_|github_pat_)[A-Za-z0-9_]{30,}")),
    ("anthropic_key", re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}")),
    ("openai_key", re.compile(r"sk-(?:proj-)?[A-Za-z0-9_-]{20,}")),
    (
        "private_key",
        re.compile(
            r"-----BEGIN [^-\n]*PRIVATE KEY-----.*?-----END [^-\n]*PRIVATE KEY-----", re.DOTALL
        ),
    ),
    # Keep matching on one line. Quoted literals can contain spaces and escapes.
    (
        "secret_assignment",
        re.compile(
            r"""(?im)\b(?:[A-Z0-9_]+_)?(?:API_KEY|SECRET|TOKEN|PASSWORD|PRIVATE_KEY)\b[ \t]*=[ \t]*"""
            r"""(?:"(?:[^"\\\r\n]|\\.)+"|'(?:[^'\\\r\n]|\\.)+'|[^\s'"]+)"""
        ),
    ),
)


def scan_and_redact(text: str, source: str) -> SanitizedText:
    matches: list[SecretMatch] = []
    redacted = text
    for kind, pattern in _PATTERNS:
        found = list(pattern.finditer(redacted))
        if found:
            matches.extend(SecretMatch(kind=kind, source=source) for _ in found)
            redacted = pattern.sub(f"[REDACTED:{kind}]", redacted)
    return SanitizedText(text=redacted, matches=tuple(matches))
