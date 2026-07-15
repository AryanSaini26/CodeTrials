"""Dry-run and confirm-gated live export scaffolds (Phase 16).

Safe live-export scaffolds. Exports default to dry-run; a live send requires an explicit confirm and
``allow_live``. The default transport makes **no network call** — it records the intent of a
source-free payload for an out-of-band operator. Tests inject a mocked transport that records a
delivery attempt without any network I/O.

Secrets are resolved by **environment variable name only** — this module checks whether the named
variables are *present* (a boolean), never reads, prints, or persists their values, and never stores
destination identifiers.
"""

from __future__ import annotations

import os
from typing import Protocol, cast

from codetrials.evidence_router.common import find_forbidden_keys, hash_obj
from codetrials.evidence_router.profiles import get_profile

SCHEMA_VERSION = "1.0"

# Destination -> the capability-registry profile that declares its secret env names.
_REGISTRY_PROFILE_FOR: dict[str, str] = {
    "slack": "slack-security",
    "jira": "jira-engineering",
    "linear": "linear-engineering",
    "pagerduty": "pagerduty-security",
    "splunk": "splunk-hec",
    "elastic": "elastic-ecs",
    "datadog": "datadog-event",
    "webhook": "generic-webhook",
}

# Destination -> reason code for the preview stage.
_PREVIEW_REASON: dict[str, str] = {
    "slack": "ROUTER_SLACK_PREVIEW_READY",
    "jira": "ROUTER_JIRA_PREVIEW_READY",
    "linear": "ROUTER_LINEAR_PREVIEW_READY",
    "pagerduty": "ROUTER_PAGERDUTY_PREVIEW_READY",
    "splunk": "ROUTER_SPLUNK_PREVIEW_READY",
    "elastic": "ROUTER_ELASTIC_PREVIEW_READY",
    "datadog": "ROUTER_DATADOG_PREVIEW_READY",
    "webhook": "ROUTER_WEBHOOK_PREVIEW_READY",
}


class Transport(Protocol):
    """A source-free export transport. Implementations must not perform network I/O in tests."""

    def deliver(self, destination: str, profile: str, payload_hash: str) -> dict[str, object]:
        ...


class NullTransport:
    """The default transport: records intent only, never performs any I/O."""

    def deliver(self, destination: str, profile: str, payload_hash: str) -> dict[str, object]:
        return {"delivered": False, "recorded_intent": True, "transport": "null"}


def secret_env_status(
    profile_name: str, env: dict[str, str] | None = None, *, destination: str = "",
) -> dict[str, bool]:
    """Return which required secret env *names* are present (never values).

    Resolves the capability-registry profile from ``profile_name`` when it names one directly, or
    from ``destination`` otherwise (audience profiles like ``security-team`` are not registry
    profiles).
    """
    source = env if env is not None else dict(os.environ)
    profile = get_profile(profile_name) or get_profile(_REGISTRY_PROFILE_FOR.get(destination, ""))
    names = profile.required_secret_env_names if profile else ()
    return {name: name in source for name in names}


def export(
    destination: str,
    profile: str,
    preview: object,
    *,
    confirm: bool = False,
    allow_live: bool = False,
    transport: Transport | None = None,
    env: dict[str, str] | None = None,
) -> dict[str, object]:
    """Prepare a dry-run or confirm-gated export. Never performs network I/O by default.

    - ``confirm=False`` (default) → dry-run scaffold with the preview payload hash.
    - ``confirm=True`` but ``allow_live=False`` → confirm-required scaffold; nothing is delivered.
    - ``confirm=True`` and ``allow_live=True`` → uses ``transport`` (default ``NullTransport``,
      which records intent only). Even here, no secret values are read, printed, or persisted.
    """
    data = cast("dict[str, object]", preview) if isinstance(preview, dict) else {}
    payload_hash = str(data.get("payload_hash", "unknown"))
    env_status = secret_env_status(profile, env, destination=destination)
    base: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "destination_kind": destination,
        "destination_profile": profile,
        "preview_payload_hash": payload_hash,
        "secret_env_names_present": env_status,
        "executed": False,
        "export_mode_bucket": "dry_run",
        "limitations": [
            "export_is_dry_run_by_default_and_confirm_gated",
            "no_network_io_secret_values_or_destination_identifiers",
        ],
    }
    if not confirm:
        base["reason"] = "export is dry-run; pass --confirm and allow_live to attempt delivery"
        base["reason_code"] = "ROUTER_EXPORT_DRY_RUN_READY"
        return _finalize_export(base)
    if not allow_live:
        base["export_mode_bucket"] = "confirm"
        base["reason"] = "live export requires allow_live_exports (disabled by default)"
        base["reason_code"] = "ROUTER_EXPORT_CONFIRM_REQUIRED"
        return _finalize_export(base)
    # Confirmed live: delegate to a transport that must not perform network I/O in tests.
    used = transport or NullTransport()
    result = used.deliver(destination, profile, payload_hash)
    base["export_mode_bucket"] = "confirm"
    base["executed"] = bool(result.get("delivered", False))
    base["transport_category"] = str(result.get("transport", "null"))
    base["recorded_intent"] = bool(result.get("recorded_intent", True))
    base["reason"] = "confirmed export routed through a source-free transport (no secrets recorded)"
    base["reason_code"] = "ROUTER_EXPORT_CONFIRM_REQUIRED"
    return _finalize_export(base)


def _finalize_export(export_result: dict[str, object]) -> dict[str, object]:
    export_result["export_hash"] = hash_obj(
        {k: v for k, v in export_result.items() if k != "export_hash"})
    if find_forbidden_keys(export_result):
        export_result["reason_code"] = "ROUTER_PRIVACY_VIOLATION"
    return export_result


def preview_reason_for(destination: str) -> str:
    return _PREVIEW_REASON.get(destination, "ROUTER_WEBHOOK_PREVIEW_READY")


# --- Mocked transports for tests (no network I/O) ----------------------------

def mock_transport(name: str) -> Transport:
    """Return a named mocked transport that records a delivery attempt without any network I/O."""

    class _Mock:
        def deliver(self, destination: str, profile: str, payload_hash: str) -> dict[str, object]:
            return {"delivered": True, "recorded_intent": True, "transport": name}

    return _Mock()


MOCK_DESTINATIONS: tuple[str, ...] = (
    "slack", "jira", "linear", "pagerduty", "splunk", "elastic", "datadog", "webhook")


def mock_transport_for(destination: str) -> Transport:
    """Return a named mocked transport for a destination (no network I/O)."""
    return mock_transport(f"mock_{destination}")
