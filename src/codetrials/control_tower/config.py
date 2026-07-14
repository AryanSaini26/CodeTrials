"""Control Tower configuration (Phase 3).

A strict, source-free Control Tower config. Source-free privacy is the default; the background
daemon, live exports, and live remediation are disabled by default. Unsafe configs (daemon/live on)
are rejected.
"""

from __future__ import annotations

from typing import cast

import yaml

CONFIG_VERSION = "1.0"


def default_config() -> str:
    """Return the default source-free Control Tower config YAML."""
    return (
        "# CodeTrials Control Tower (continuous agentic exposure) config\n"
        f'version: "{CONFIG_VERSION}"\n'
        "mode: fixture_first\n"
        "privacy_profile: source_free\n"
        "default_live_mode: dry_run\n"
        "allow_background_daemon: false\n"
        "allow_live_exports: false\n"
        "allow_live_remediation: false\n"
        "snapshot:\n"
        "  include_exposure: true\n"
        "  include_identity: true\n"
        "  include_mcp_trust: true\n"
        "  include_change: true\n"
        "  include_live: true\n"
        "  include_gateway: true\n"
        "  include_adr: true\n"
        "  include_trust: true\n"
        "drift:\n"
        "  compare_hashes_only: true\n"
        "controls:\n"
        "  validate_source_free: true\n"
        "slo:\n"
        "  use_buckets_only: true\n"
        "exports:\n"
        "  dry_run_default: true\n"
        "  confirm_required: true\n"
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
    if data.get("allow_live_exports") is True:
        errors.append("allow_live_exports must be false (no live exports)")
    if data.get("allow_live_remediation") is True:
        errors.append("allow_live_remediation must be false (no live remediation)")
    if str(data.get("default_live_mode", "dry_run")) not in ("dry_run", "confirm"):
        errors.append("default_live_mode must be dry_run or confirm")

    exports = data.get("exports")
    if isinstance(exports, dict):
        exp = cast("dict[str, object]", exports)
        if exp.get("confirm_required") is False:
            errors.append("exports.confirm_required must be true")
        if exp.get("dry_run_default") is False:
            errors.append("exports.dry_run_default must be true")

    return (not errors), errors


def parse_config(text: str | None) -> dict[str, object]:
    """Parse a config into a settings dict, falling back to safe source-free defaults."""
    settings: dict[str, object] = {
        "version": CONFIG_VERSION,
        "mode": "fixture_first",
        "privacy_profile": "source_free",
        "default_live_mode": "dry_run",
        "allow_background_daemon": False,
        "allow_live_exports": False,
        "allow_live_remediation": False,
        "compare_hashes_only": True,
        "exports_confirm_required": True,
        "exports_dry_run_default": True,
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
    for key in ("mode", "privacy_profile", "default_live_mode"):
        if data.get(key) is not None:
            settings[key] = str(data[key])
    for key in ("allow_background_daemon", "allow_live_exports", "allow_live_remediation"):
        settings[key] = bool(data.get(key, False))
    drift = data.get("drift")
    if isinstance(drift, dict):
        settings["compare_hashes_only"] = bool(
            cast("dict[str, object]", drift).get("compare_hashes_only", True))
    exports = data.get("exports")
    if isinstance(exports, dict):
        exp = cast("dict[str, object]", exports)
        settings["exports_confirm_required"] = bool(exp.get("confirm_required", True))
        settings["exports_dry_run_default"] = bool(exp.get("dry_run_default", True))
    return settings
