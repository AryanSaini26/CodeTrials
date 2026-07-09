"""Unified Console configuration (Phase 3).

A minimal, source-free console config: which existing systems to summarize, the privacy profile,
and display limits. Source-free display is the default.
"""

from __future__ import annotations

from typing import cast

import yaml

CONFIG_VERSION = "1.0"

_SOURCES: tuple[str, ...] = ("sensor", "pilot", "adr", "trust", "gateway", "redteam")
_OPTIONAL_SOURCES: frozenset[str] = frozenset({"redteam"})


def default_config() -> str:
    """Return the default console config YAML."""
    lines = [
        "# CodeTrials unified console config",
        f'version: "{CONFIG_VERSION}"',
        "mode: local",
        "default_scenario: github-mcp-ci-agent-trace",
        "sources:",
    ]
    for source in _SOURCES:
        lines.append(f"  {source}: {'optional' if source in _OPTIONAL_SOURCES else 'enabled'}")
    lines.extend([
        "privacy:",
        "  profile: source_free",
        "display:",
        "  max_sessions: 25",
        "  max_incidents: 25",
        "  show_only_public_safe_fields: true",
    ])
    return "\n".join(lines) + "\n"


def validate_config(text: str) -> tuple[bool, list[str]]:
    errors: list[str] = []
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError as error:
        return False, [f"invalid yaml: {error}"]
    if not isinstance(raw, dict):
        return False, ["config is not a mapping"]
    data = cast("dict[str, object]", raw)
    if str(data.get("version")) != CONFIG_VERSION:
        errors.append(f"version must be {CONFIG_VERSION}")
    sources = data.get("sources")
    if not isinstance(sources, dict):
        errors.append("missing sources mapping")
    else:
        for source, value in cast("dict[str, object]", sources).items():
            if str(value) not in ("enabled", "disabled", "optional"):
                errors.append(f"invalid source setting for {source}: {value!r}")
    privacy = data.get("privacy")
    if not isinstance(privacy, dict):
        errors.append("missing privacy mapping")
    elif cast("dict[str, object]", privacy).get("profile") not in (
        "source_free", "strict", "internal_demo"):
        errors.append("privacy.profile must be source_free/strict/internal_demo")
    display = data.get("display")
    if not isinstance(display, dict):
        errors.append("missing display mapping")
    elif cast("dict[str, object]", display).get("show_only_public_safe_fields") is False:
        errors.append("display.show_only_public_safe_fields must be true (source-free default)")
    return (not errors), errors


def parse_config(text: str | None) -> dict[str, object]:
    """Parse a console config into a settings dict, falling back to defaults."""
    settings: dict[str, object] = {
        "version": CONFIG_VERSION,
        "mode": "local",
        "default_scenario": "github-mcp-ci-agent-trace",
        "enabled_sources": list(_SOURCES),
        "privacy_profile": "source_free",
        "max_sessions": 25,
        "max_incidents": 25,
    }
    if not text:
        return settings
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError:
        return settings
    if not isinstance(raw, dict):
        return settings
    data = cast("dict[str, object]", raw)
    sources = data.get("sources")
    if isinstance(sources, dict):
        settings["enabled_sources"] = [
            str(name) for name, value in cast("dict[str, object]", sources).items()
            if str(value) in ("enabled", "optional")]
    privacy = data.get("privacy")
    if isinstance(privacy, dict):
        profile = cast("dict[str, object]", privacy).get("profile")
        if profile:
            settings["privacy_profile"] = str(profile)
    display = data.get("display")
    if isinstance(display, dict):
        display_data = cast("dict[str, object]", display)
        for key in ("max_sessions", "max_incidents"):
            value = display_data.get(key)
            if isinstance(value, int):
                settings[key] = value
    return settings
