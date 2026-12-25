"""Enterprise configuration model (v2.3).

A small, explicit YAML config describing deployment mode, privacy mode, enabled integrations, and
the default policy profile. Rendered/validated without a third-party YAML dependency (the repo keeps
YAML handling minimal and deterministic). Public-safe: no secrets, no URLs, no private data.
"""

from __future__ import annotations

from typing import cast

CONFIG_VERSION = "1.0"
DEPLOYMENT_MODES: tuple[str, ...] = ("local_self_hosted", "self_hosted", "airgapped")
PRIVACY_MODES: tuple[str, ...] = ("aggregate_only", "hashes_only", "strict")
_INTEGRATION_KEYS: tuple[str, ...] = (
    "github_app", "mcp_gateway", "github_actions", "secrets_fixture",
)


def default_config() -> dict[str, object]:
    return {
        "version": CONFIG_VERSION,
        "deployment_mode": "local_self_hosted",
        "privacy_mode": "aggregate_only",
        "integrations": {
            "github_app": "enabled",
            "mcp_gateway": "enabled",
            "github_actions": "enabled",
            "secrets_fixture": "enabled",
        },
        "policies": {"default_profile": "github-mcp-ci"},
    }


def render_config(config: dict[str, object]) -> str:
    """Render the config to deterministic YAML (flat, two-level nesting only)."""
    integrations = cast("dict[str, object]", config.get("integrations", {}))
    policies = cast("dict[str, object]", config.get("policies", {}))
    lines = [
        f'version: "{config.get("version", CONFIG_VERSION)}"',
        f"deployment_mode: {config.get('deployment_mode', 'local_self_hosted')}",
        f"privacy_mode: {config.get('privacy_mode', 'aggregate_only')}",
        "integrations:",
    ]
    for key in _INTEGRATION_KEYS:
        lines.append(f"  {key}: {integrations.get(key, 'disabled')}")
    lines.append("policies:")
    lines.append(f"  default_profile: {policies.get('default_profile', 'github-mcp-ci')}")
    return "\n".join(lines) + "\n"


def parse_config(text: str) -> dict[str, object]:
    """Parse the deterministic YAML produced by :func:`render_config`."""
    config: dict[str, object] = {}
    integrations: dict[str, object] = {}
    policies: dict[str, object] = {}
    section: str | None = None
    for raw_line in text.splitlines():
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            continue
        indented = raw_line.startswith((" ", "\t"))
        key, _, value = raw_line.strip().partition(":")
        key = key.strip()
        value = value.strip().strip('"')
        if not indented:
            if value == "":
                section = key
                continue
            section = None
            config[key] = value
        elif section == "integrations":
            integrations[key] = value
        elif section == "policies":
            policies[key] = value
    if integrations:
        config["integrations"] = integrations
    if policies:
        config["policies"] = policies
    return config


def validate_config(config: dict[str, object]) -> list[str]:
    """Return a list of validation errors; empty means valid."""
    errors: list[str] = []
    if str(config.get("version", "")) != CONFIG_VERSION:
        errors.append(f"version must be {CONFIG_VERSION}")
    if str(config.get("deployment_mode", "")) not in DEPLOYMENT_MODES:
        errors.append(f"deployment_mode must be one of {', '.join(DEPLOYMENT_MODES)}")
    if str(config.get("privacy_mode", "")) not in PRIVACY_MODES:
        errors.append(f"privacy_mode must be one of {', '.join(PRIVACY_MODES)}")
    integrations = config.get("integrations")
    if not isinstance(integrations, dict):
        errors.append("integrations section is required")
    else:
        for key, value in cast("dict[str, object]", integrations).items():
            if str(value) not in {"enabled", "disabled"}:
                errors.append(f"integration {key} must be enabled or disabled")
    policies = config.get("policies")
    if not isinstance(policies, dict):
        errors.append("policies section is required")
    else:
        from codetrials.enterprise.reasons import POLICY_PROFILES

        profile = str(cast("dict[str, object]", policies).get("default_profile", ""))
        if profile not in POLICY_PROFILES:
            errors.append(f"default_profile must be one of {', '.join(POLICY_PROFILES)}")
    return errors


def is_valid_config(config: dict[str, object]) -> bool:
    return not validate_config(config)
