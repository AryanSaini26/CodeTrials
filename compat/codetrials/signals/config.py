"""Strict Signal Exchange configuration.

Production live push is **disabled by default**. The delivery mode must be one of a small allowlist,
and live-push (``push-confirmed``) requires an explicit, separately confirmed configuration. Parsing
is deliberately tiny (no YAML dependency beyond simple ``key: value`` lines) and unsafe defaults
is rejected. Config carries no endpoint URLs, tokens, or secrets — those live in private operational
configuration and wire messages only.
"""

from __future__ import annotations

DELIVERY_MODES: tuple[str, ...] = (
    "local-fixture",
    "offline-demo",
    "push-dry-run",
    "push-confirmed",
    "poll-fixture",
    "production-disabled",
)

# Modes that would contact the network; each requires explicit opt-in and confirmation.
_LIVE_MODES: frozenset[str] = frozenset({"push-confirmed"})


def default_config() -> str:
    """A safe, source-free default config (offline; production disabled)."""
    return (
        'version: "1.0"\n'
        "privacy_profile: source_free\n"
        "delivery_mode: offline-demo\n"
        "allow_live_push: false\n"
        "allow_production: false\n"
        "require_https_production: true\n"
        "max_event_body_bytes: 65536\n"
        "clock_skew_seconds: 120\n"
    )


def parse_config(raw: str | None) -> dict[str, object]:
    """Parse a signals config into a normalized settings dict (safe defaults on ``None``)."""
    settings: dict[str, object] = {
        "version": "1.0",
        "privacy_profile": "source_free",
        "delivery_mode": "offline-demo",
        "allow_live_push": False,
        "allow_production": False,
        "require_https_production": True,
        "max_event_body_bytes": 65536,
        "clock_skew_seconds": 120,
    }
    if not raw:
        return settings
    for line in raw.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip().strip('"')
        if key in ("allow_live_push", "allow_production", "require_https_production"):
            settings[key] = value.lower() == "true"
        elif key in ("max_event_body_bytes", "clock_skew_seconds"):
            settings[key] = int(value) if value.isdigit() else settings[key]
        elif key in settings:
            settings[key] = value
    return settings


def validate_config(raw: str | None) -> tuple[bool, list[str]]:
    """Validate a signals config; unsafe or inconsistent configs fail closed."""
    errors: list[str] = []
    settings = parse_config(raw)
    mode = str(settings["delivery_mode"])
    if mode not in DELIVERY_MODES:
        errors.append(f"unknown delivery_mode: {mode}")
    # Live push must be explicitly allowed AND confirmed via push-confirmed mode.
    if mode in _LIVE_MODES and not settings["allow_live_push"]:
        errors.append("push-confirmed requires allow_live_push: true")
    if settings["allow_production"] and not settings["require_https_production"]:
        errors.append("production requires require_https_production: true")
    if str(settings["privacy_profile"]) != "source_free":
        errors.append("privacy_profile must be source_free")
    body = settings["max_event_body_bytes"]
    if not isinstance(body, int) or body <= 0 or body > 1_048_576:
        errors.append("max_event_body_bytes must be in (0, 1048576]")
    return (not errors, errors)


def is_live_mode(settings: dict[str, object]) -> bool:
    return str(settings.get("delivery_mode")) in _LIVE_MODES and bool(
        settings.get("allow_live_push"))
