"""Pilot appliance configuration (Phase 4).

A strict, source-free, local-first appliance config. Source-free privacy and local self-hosted mode
are the defaults; live connectors, live exports, and background jobs are disabled by default. Unsafe
configs (live connectors/exports/background jobs on) are rejected.
"""

from __future__ import annotations

from typing import cast

import yaml

CONFIG_VERSION = "1.0"


def default_config() -> str:
    """Return the default source-free pilot appliance config YAML."""
    return (
        "# CodeTrials Paid Pilot Appliance config\n"
        f'version: "{CONFIG_VERSION}"\n'
        "mode: local_self_hosted\n"
        "privacy_profile: source_free\n"
        "deployment_profile: docker_compose\n"
        "allow_live_connectors: false\n"
        "allow_live_exports: false\n"
        "allow_background_jobs: false\n"
        "frontend:\n"
        "  enabled: true\n"
        "backend:\n"
        "  enabled: true\n"
        "storage:\n"
        "  local_only: true\n"
        "proof:\n"
        "  required: true\n"
        "security_review:\n"
        "  package_required: true\n"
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
    if data.get("mode") not in ("local_self_hosted", "dev"):
        errors.append("mode must be local_self_hosted or dev")
    if data.get("privacy_profile") not in ("source_free", "strict"):
        errors.append("privacy_profile must be source_free or strict")
    if data.get("deployment_profile") not in ("docker_compose", "local_process"):
        errors.append("deployment_profile must be docker_compose or local_process")
    if data.get("allow_live_connectors") is True:
        errors.append("allow_live_connectors must be false (dry-run/confirm-gated)")
    if data.get("allow_live_exports") is True:
        errors.append("allow_live_exports must be false")
    if data.get("allow_background_jobs") is True:
        errors.append("allow_background_jobs must be false (no background daemon)")

    storage = data.get("storage")
    if isinstance(storage, dict) and cast("dict[str, object]", storage).get("local_only") is False:
        errors.append("storage.local_only must be true")
    proof = data.get("proof")
    if isinstance(proof, dict) and cast("dict[str, object]", proof).get("required") is False:
        errors.append("proof.required must be true")

    return (not errors), errors


def parse_config(text: str | None) -> dict[str, object]:
    """Parse a config into a settings dict, falling back to safe source-free defaults."""
    settings: dict[str, object] = {
        "version": CONFIG_VERSION,
        "mode": "local_self_hosted",
        "privacy_profile": "source_free",
        "deployment_profile": "docker_compose",
        "allow_live_connectors": False,
        "allow_live_exports": False,
        "allow_background_jobs": False,
        "storage_local_only": True,
        "proof_required": True,
        "security_review_package_required": True,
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
    for key in ("mode", "privacy_profile", "deployment_profile"):
        if data.get(key) is not None:
            settings[key] = str(data[key])
    for key in ("allow_live_connectors", "allow_live_exports", "allow_background_jobs"):
        settings[key] = bool(data.get(key, False))
    storage = data.get("storage")
    if isinstance(storage, dict):
        settings["storage_local_only"] = bool(
            cast("dict[str, object]", storage).get("local_only", True))
    proof = data.get("proof")
    if isinstance(proof, dict):
        settings["proof_required"] = bool(cast("dict[str, object]", proof).get("required", True))
    return settings
