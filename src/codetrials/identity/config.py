"""Agent Identity Fabric configuration (Phase 3).

A strict, source-free identity config. Source-free privacy is the default; live access changes and
live revocation are disabled by default; storing real names/emails/usernames is disabled by default.
Unsafe configs (live changes on, real identifiers on) are rejected.
"""

from __future__ import annotations

from typing import cast

import yaml

CONFIG_VERSION = "1.0"


def default_config() -> str:
    """Return the default source-free identity config YAML."""
    return (
        "# CodeTrials agent identity & authorization config\n"
        f'version: "{CONFIG_VERSION}"\n'
        "mode: fixture_first\n"
        "privacy_profile: source_free\n"
        "default_live_mode: dry_run\n"
        "allow_live_access_changes: false\n"
        "allow_live_revocation: false\n"
        "policy_profile: default\n"
        "identity:\n"
        "  store_real_names: false\n"
        "  store_emails: false\n"
        "  store_usernames: false\n"
        "authorization:\n"
        "  require_time_window: true\n"
        "  require_task_scope: true\n"
        "  require_tool_scope: true\n"
        "review:\n"
        "  stale_identity_days_bucket: medium\n"
        "revocation:\n"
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
    # Live safety: access changes and revocation must be off by default.
    if data.get("allow_live_access_changes") is True:
        errors.append("allow_live_access_changes must be false (no auto-grant)")
    if data.get("allow_live_revocation") is True:
        errors.append("allow_live_revocation must be false (no auto-revoke)")
    if str(data.get("default_live_mode", "dry_run")) not in ("dry_run", "confirm"):
        errors.append("default_live_mode must be dry_run or confirm")

    identity = data.get("identity")
    if not isinstance(identity, dict):
        errors.append("missing identity mapping")
    else:
        idmap = cast("dict[str, object]", identity)
        for field in ("store_real_names", "store_emails", "store_usernames"):
            if idmap.get(field) is True:
                errors.append(f"identity.{field} must be false (source-free)")

    revocation = data.get("revocation")
    if isinstance(revocation, dict) and cast(
        "dict[str, object]", revocation).get("confirm_required") is False:
        errors.append("revocation.confirm_required must be true")

    return (not errors), errors


def parse_config(text: str | None) -> dict[str, object]:
    """Parse a config into a settings dict, falling back to safe source-free defaults."""
    settings: dict[str, object] = {
        "version": CONFIG_VERSION,
        "mode": "fixture_first",
        "privacy_profile": "source_free",
        "default_live_mode": "dry_run",
        "allow_live_access_changes": False,
        "allow_live_revocation": False,
        "policy_profile": "default",
        "store_real_names": False,
        "store_emails": False,
        "store_usernames": False,
        "revocation_confirm_required": True,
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
    for key in ("mode", "privacy_profile", "default_live_mode", "policy_profile"):
        if data.get(key) is not None:
            settings[key] = str(data[key])
    for key in ("allow_live_access_changes", "allow_live_revocation"):
        settings[key] = bool(data.get(key, False))
    identity = data.get("identity")
    if isinstance(identity, dict):
        idmap = cast("dict[str, object]", identity)
        for field in ("store_real_names", "store_emails", "store_usernames"):
            settings[field] = bool(idmap.get(field, False))
    return settings
