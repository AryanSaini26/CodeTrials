"""Contracts workspace configuration (Trial 005).

A strict, source-free contracts config. Source-free privacy is the default; there is no background
daemon and no live external calls. Unsafe configs (background daemon on, live delivery on) are
rejected.
"""

from __future__ import annotations

from typing import cast

import yaml

CONFIG_VERSION = "1.0"


def default_config() -> str:
    """Return the default source-free contracts config YAML."""
    return (
        "# CodeTrials Continuous Assurance (AI Agent Assurance Contracts) config\n"
        f'version: "{CONFIG_VERSION}"\n'
        "mode: fixture_first\n"
        "privacy_profile: source_free\n"
        "strict_schema: true\n"
        "allow_background_daemon: false\n"
        "allow_live_delivery: false\n"
        "proof:\n"
        "  required: true\n"
    )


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
    if data.get("privacy_profile") not in ("source_free", "strict"):
        errors.append("privacy_profile must be source_free or strict")
    if data.get("allow_background_daemon") is True:
        errors.append("allow_background_daemon must be false (no background daemon)")
    if data.get("allow_live_delivery") is True:
        errors.append("allow_live_delivery must be false")
    proof = data.get("proof")
    if isinstance(proof, dict) and cast("dict[str, object]", proof).get("required") is False:
        errors.append("proof.required must be true")
    return (not errors), errors


def parse_config(text: str | None) -> dict[str, object]:
    settings: dict[str, object] = {
        "version": CONFIG_VERSION,
        "mode": "fixture_first",
        "privacy_profile": "source_free",
        "strict_schema": True,
        "allow_background_daemon": False,
        "allow_live_delivery": False,
        "proof_required": True,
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
    for key in ("mode", "privacy_profile"):
        if data.get(key) is not None:
            settings[key] = str(data[key])
    settings["strict_schema"] = bool(data.get("strict_schema", True))
    for key in ("allow_background_daemon", "allow_live_delivery"):
        settings[key] = bool(data.get(key, False))
    return settings
