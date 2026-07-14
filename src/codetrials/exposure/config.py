"""Agentic Exposure Management configuration (Phase 3).

A strict, source-free exposure config. Source-free privacy is the default; live discovery and live
remediation are disabled by default. Unsafe configs (live discovery/remediation on) are rejected.
"""

from __future__ import annotations

from typing import cast

import yaml

CONFIG_VERSION = "1.0"


def default_config() -> str:
    """Return the default source-free exposure config YAML."""
    return (
        "# CodeTrials agentic exposure management config\n"
        f'version: "{CONFIG_VERSION}"\n'
        "mode: fixture_first\n"
        "privacy_profile: source_free\n"
        "default_live_mode: dry_run\n"
        "allow_live_discovery: false\n"
        "allow_live_remediation: false\n"
        "graph:\n"
        "  include_identity: true\n"
        "  include_mcp_trust: true\n"
        "  include_change: true\n"
        "  include_live: true\n"
        "  include_gateway: true\n"
        "  include_adr: true\n"
        "  include_trust: true\n"
        "simulation:\n"
        "  safe_fixture_only: true\n"
        "  max_path_depth_bucket: medium\n"
        "remediation:\n"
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
    # Live safety: discovery and remediation must be off by default.
    if data.get("allow_live_discovery") is True:
        errors.append("allow_live_discovery must be false (no live discovery)")
    if data.get("allow_live_remediation") is True:
        errors.append("allow_live_remediation must be false (no live remediation)")
    if str(data.get("default_live_mode", "dry_run")) not in ("dry_run", "confirm"):
        errors.append("default_live_mode must be dry_run or confirm")

    simulation = data.get("simulation")
    if isinstance(simulation, dict):
        sim = cast("dict[str, object]", simulation)
        if sim.get("safe_fixture_only") is False:
            errors.append("simulation.safe_fixture_only must be true (no live simulation)")

    remediation = data.get("remediation")
    if isinstance(remediation, dict):
        rem = cast("dict[str, object]", remediation)
        if rem.get("confirm_required") is False:
            errors.append("remediation.confirm_required must be true")
        if rem.get("dry_run_default") is False:
            errors.append("remediation.dry_run_default must be true")

    return (not errors), errors


def parse_config(text: str | None) -> dict[str, object]:
    """Parse a config into a settings dict, falling back to safe source-free defaults."""
    settings: dict[str, object] = {
        "version": CONFIG_VERSION,
        "mode": "fixture_first",
        "privacy_profile": "source_free",
        "default_live_mode": "dry_run",
        "allow_live_discovery": False,
        "allow_live_remediation": False,
        "safe_fixture_only": True,
        "max_path_depth_bucket": "medium",
        "remediation_confirm_required": True,
        "remediation_dry_run_default": True,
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
    for key in ("allow_live_discovery", "allow_live_remediation"):
        settings[key] = bool(data.get(key, False))
    simulation = data.get("simulation")
    if isinstance(simulation, dict):
        sim = cast("dict[str, object]", simulation)
        settings["safe_fixture_only"] = bool(sim.get("safe_fixture_only", True))
        if sim.get("max_path_depth_bucket") is not None:
            settings["max_path_depth_bucket"] = str(sim["max_path_depth_bucket"])
    remediation = data.get("remediation")
    if isinstance(remediation, dict):
        rem = cast("dict[str, object]", remediation)
        settings["remediation_confirm_required"] = bool(rem.get("confirm_required", True))
        settings["remediation_dry_run_default"] = bool(rem.get("dry_run_default", True))
    return settings
