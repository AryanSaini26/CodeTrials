"""Evidence Router configuration (Phase 3).

A strict, source-free routing config. Source-free privacy is the default; live exports and
background delivery are disabled by default; destination identifiers and webhook URLs are never
stored. Unsafe configs (live exports on, destination-identifier storage on) are rejected.
"""

from __future__ import annotations

from typing import cast

import yaml

CONFIG_VERSION = "1.0"

_DESTINATIONS: tuple[str, ...] = (
    "slack", "jira", "linear", "github", "pagerduty", "splunk", "elastic", "datadog", "webhook")


def default_config() -> str:
    """Return the default source-free Evidence Router config YAML."""
    lines = [
        "# CodeTrials Evidence Router (enterprise security workflow integrations) config",
        f'version: "{CONFIG_VERSION}"',
        "mode: fixture_first",
        "privacy_profile: source_free",
        "default_export_mode: dry_run",
        "allow_live_exports: false",
        "allow_background_delivery: false",
        "store_destination_identifiers: false",
        "store_webhook_urls: false",
        "proof_required_for_export: true",
        "redaction_required: true",
        "destinations:",
    ]
    lines.extend(f"  {name}: preview_only" for name in _DESTINATIONS)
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
    if data.get("privacy_profile") not in ("source_free", "strict"):
        errors.append("privacy_profile must be source_free or strict")
    if str(data.get("default_export_mode", "dry_run")) not in ("dry_run", "confirm", "preview"):
        errors.append("default_export_mode must be preview, dry_run, or confirm")
    if data.get("allow_live_exports") is True:
        errors.append("allow_live_exports must be false (exports are dry-run/confirm-gated)")
    if data.get("allow_background_delivery") is True:
        errors.append("allow_background_delivery must be false (no background delivery daemon)")
    if data.get("store_destination_identifiers") is True:
        errors.append("store_destination_identifiers must be false (source-free)")
    if data.get("store_webhook_urls") is True:
        errors.append("store_webhook_urls must be false (source-free)")
    if data.get("proof_required_for_export") is False:
        errors.append("proof_required_for_export must be true")
    if data.get("redaction_required") is False:
        errors.append("redaction_required must be true")

    destinations = data.get("destinations")
    if isinstance(destinations, dict):
        dests = cast("dict[str, object]", destinations)
        for name, value in dests.items():
            if str(value) not in ("preview_only", "dry_run", "confirm"):
                errors.append(f"destination {name} must be preview_only/dry_run/confirm")

    return (not errors), errors


def parse_config(text: str | None) -> dict[str, object]:
    """Parse a config into a settings dict, falling back to safe source-free defaults."""
    settings: dict[str, object] = {
        "version": CONFIG_VERSION,
        "mode": "fixture_first",
        "privacy_profile": "source_free",
        "default_export_mode": "dry_run",
        "allow_live_exports": False,
        "allow_background_delivery": False,
        "store_destination_identifiers": False,
        "store_webhook_urls": False,
        "proof_required_for_export": True,
        "redaction_required": True,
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
    for key in ("mode", "privacy_profile", "default_export_mode"):
        if data.get(key) is not None:
            settings[key] = str(data[key])
    for key in ("allow_live_exports", "allow_background_delivery",
                "store_destination_identifiers", "store_webhook_urls"):
        settings[key] = bool(data.get(key, False))
    for key in ("proof_required_for_export", "redaction_required"):
        settings[key] = bool(data.get(key, True))
    return settings
