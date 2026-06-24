"""Heuristics for detecting the agent/vendor behind a piece of work."""

from __future__ import annotations

import re

# Maps a normalized vendor key to substrings that imply it.
_VENDOR_HINTS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("anthropic", ("claude", "claude-code", "claude-tag", "anthropic")),
    ("openai", ("codex", "openai", "gpt")),
    ("github", ("copilot", "github-actions", "dependabot")),
    ("cursor", ("cursor",)),
    ("cognition", ("devin",)),
    ("openhands", ("openhands", "opendevin")),
    ("google", ("gemini", "jules")),
)

_BOT_PATTERN = re.compile(r"\[bot\]$|-bot$|^bot-", re.IGNORECASE)


def detect_vendor(agent_name: str) -> str | None:
    """Return a normalized vendor key for an agent name, if recognizable."""
    lowered = agent_name.lower()
    for vendor, hints in _VENDOR_HINTS:
        if any(hint in lowered for hint in hints):
            return vendor
    return None


def detect_agent_from_signals(
    *, author: str | None, branch: str | None, body: str | None, labels: tuple[str, ...]
) -> str | None:
    """Infer an agent name from PR/commit signals when not given explicitly."""
    candidates: list[str] = []
    if author:
        candidates.append(author)
    if branch:
        candidates.append(branch)
    for label in labels:
        candidates.append(label)
    if body:
        candidates.append(body[:200])
    for candidate in candidates:
        vendor = detect_vendor(candidate)
        if vendor is not None:
            return _vendor_to_agent(vendor)
    if author and _BOT_PATTERN.search(author):
        return author
    return None


def _vendor_to_agent(vendor: str) -> str:
    return {
        "anthropic": "claude",
        "openai": "codex",
        "github": "copilot",
        "cursor": "cursor",
        "cognition": "devin",
        "openhands": "openhands",
        "google": "gemini",
    }.get(vendor, vendor)
