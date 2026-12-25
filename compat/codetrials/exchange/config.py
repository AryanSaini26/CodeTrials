"""Exchange workspace configuration (Trial 005).

A strict, source-free exchange config. Fail-closed for protected actions is the default; live issuer
registration and background jobs are disabled by default. Unsafe configs (fail-open, background
daemon on) are rejected.
"""

from __future__ import annotations

from typing import cast

import yaml

CONFIG_VERSION = "1.0"


def default_config() -> str:
    """Return the default source-free exchange config YAML."""
    return (
        "# CodeTrials Agent Trust Exchange config\n"
        f'version: "{CONFIG_VERSION}"\n'
        "mode: fixture_first\n"
        "privacy_profile: source_free\n"
        "fail_closed: true\n"
        "allow_background_daemon: false\n"
        "allow_live_issuer_registration: false\n"
        "default_passport_lifetime_minutes: 10\n"
        "verify:\n"
        "  require_signed_passport: true\n"
        "  require_trusted_issuer: true\n"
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
    if data.get("fail_closed") is False:
        errors.append("fail_closed must be true (protected actions fail closed)")
    if data.get("allow_background_daemon") is True:
        errors.append("allow_background_daemon must be false (no background daemon)")
    if data.get("allow_live_issuer_registration") is True:
        errors.append("allow_live_issuer_registration must be false")
    lifetime = data.get("default_passport_lifetime_minutes", 10)
    try:
        if int(str(lifetime)) > 60:
            errors.append("default_passport_lifetime_minutes must be <= 60 (short-lived)")
    except (TypeError, ValueError):
        errors.append("default_passport_lifetime_minutes must be an integer")
    verify = data.get("verify")
    if isinstance(verify, dict):
        v = cast("dict[str, object]", verify)
        if v.get("require_signed_passport") is False:
            errors.append("verify.require_signed_passport must be true")
        if v.get("require_trusted_issuer") is False:
            errors.append("verify.require_trusted_issuer must be true")
    return (not errors), errors


def parse_config(text: str | None) -> dict[str, object]:
    settings: dict[str, object] = {
        "version": CONFIG_VERSION,
        "mode": "fixture_first",
        "privacy_profile": "source_free",
        "fail_closed": True,
        "allow_background_daemon": False,
        "allow_live_issuer_registration": False,
        "default_passport_lifetime_minutes": 10,
        "require_signed_passport": True,
        "require_trusted_issuer": True,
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
    settings["fail_closed"] = bool(data.get("fail_closed", True))
    for key in ("allow_background_daemon", "allow_live_issuer_registration"):
        settings[key] = bool(data.get(key, False))
    try:
        settings["default_passport_lifetime_minutes"] = int(
            str(data.get("default_passport_lifetime_minutes", 10)))
    except (TypeError, ValueError):
        settings["default_passport_lifetime_minutes"] = 10
    verify = data.get("verify")
    if isinstance(verify, dict):
        v = cast("dict[str, object]", verify)
        settings["require_signed_passport"] = bool(v.get("require_signed_passport", True))
        settings["require_trusted_issuer"] = bool(v.get("require_trusted_issuer", True))
    return settings
