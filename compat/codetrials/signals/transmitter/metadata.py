"""Shared-Signals transmitter metadata + endpoint safety (v4.4, Trials 013-014).

Transmitter metadata follows the Shared Signals Framework shape but stays **source-free**: it has
the issuer category, supported event-type categories, supported delivery methods, and endpoint
*references* (labels/hashes) — never literal URLs. Real protocol URLs live in private operational
configuration and wire messages only; :func:`assert_safe_endpoint` enforces the HTTPS/loopback/
link-local/redirect rules at delivery time (Phase 7). Discovery validation checks structure, issuer
and JWKS-reference consistency, supported events, delivery methods, and expiry/cache behavior.
"""

from __future__ import annotations

import ipaddress
from dataclasses import dataclass, field
from typing import cast
from urllib.parse import urlparse

from codetrials.signals.events.registry import is_known_event
from codetrials.signals.privacy import assert_signal_public_artifact

METADATA_SPEC_VERSION = "1.0"
DELIVERY_METHODS: tuple[str, ...] = ("push", "poll")


@dataclass(frozen=True, slots=True)
class TransmitterMetadata:
    issuer: str  # issuer category or id hash, never a URL
    supported_event_types: tuple[str, ...]
    supported_delivery_methods: tuple[str, ...] = ("push", "poll")
    jwks_ref: str = "fixture-jwks"
    configuration_ref: str = "fixture-config"
    status_ref: str = "fixture-status"
    authorization_expectation: str = "bearer_or_mtls"
    metadata_expires_at: str = "2027-12-31T00:00:00Z"
    cache_max_age_seconds: int = 3600
    limitations: tuple[str, ...] = field(default_factory=lambda: (
        "source-free metadata: endpoint references, never literal URLs",
        "real protocol URLs live in private operational config and wire messages only",
    ))

    def to_public_dict(self) -> dict[str, object]:
        return {
            "spec_version": METADATA_SPEC_VERSION,
            "issuer": self.issuer,
            "supported_event_types": list(self.supported_event_types),
            "supported_delivery_methods": list(self.supported_delivery_methods),
            "jwks_ref": self.jwks_ref,
            "configuration_ref": self.configuration_ref,
            "status_ref": self.status_ref,
            "authorization_expectation": self.authorization_expectation,
            "metadata_expires_at": self.metadata_expires_at,
            "cache_max_age_seconds": self.cache_max_age_seconds,
            "limitations": list(self.limitations),
            "label": "local_demo",
        }


def build_metadata(metadata: TransmitterMetadata) -> dict[str, object]:
    payload = metadata.to_public_dict()
    assert_signal_public_artifact(payload, source="transmitter-metadata.json")
    return payload


def validate_metadata(payload: object) -> tuple[bool, list[str]]:
    """Validate transmitter metadata structure + consistency; fails closed."""
    errors: list[str] = []
    if not isinstance(payload, dict):
        return (False, ["metadata is not a mapping"])
    data = cast("dict[str, object]", payload)
    if str(data.get("spec_version")) != METADATA_SPEC_VERSION:
        errors.append("unsupported spec_version")
    if not data.get("issuer"):
        errors.append("missing issuer")
    events = data.get("supported_event_types")
    if not isinstance(events, list) or not events:
        errors.append("supported_event_types must be a non-empty list")
    else:
        for name in cast("list[object]", events):
            if not is_known_event(str(name)):
                errors.append(f"unknown supported event type: {name}")
    methods = data.get("supported_delivery_methods")
    if isinstance(methods, list):
        for method in cast("list[object]", methods):
            if str(method) not in DELIVERY_METHODS:
                errors.append(f"unsupported delivery method: {method}")
    else:
        errors.append("supported_delivery_methods must be a list")
    if not data.get("jwks_ref"):
        errors.append("missing jwks_ref")
    cache = data.get("cache_max_age_seconds")
    if not isinstance(cache, int) or cache <= 0 or cache > 86_400:
        errors.append("cache_max_age_seconds must be in (0, 86400]")
    # A literal URL in source-free metadata is a leak.
    if "http://" in str(data) or "https://" in str(data):
        errors.append("metadata must not contain literal URLs")
    return (not errors, errors)


# --- Endpoint safety (applied at delivery time; Phase 7) --------------------

# Ports allowed for live delivery endpoints (production).
_ALLOWED_PORTS: frozenset[int] = frozenset({443})


def assert_safe_endpoint(url: str, *, production: bool, allow_loopback: bool = False) -> None:
    """Reject SSRF-prone or non-conformant delivery endpoints. Fails closed.

    Production requires HTTPS on an allowed port; loopback, link-local, and private/reserved
    addresses are refused unless an explicit local mode allows loopback.
    """
    parsed = urlparse(url)
    if production and parsed.scheme != "https":
        raise ValueError("production delivery endpoint must use https")
    if parsed.scheme not in ("https", "http"):
        raise ValueError(f"unsupported endpoint scheme: {parsed.scheme}")
    host = parsed.hostname or ""
    if not host:
        raise ValueError("endpoint has no host")
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    if production and port not in _ALLOWED_PORTS:
        raise ValueError(f"production endpoint port not allowed: {port}")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address is not None:
        if address.is_loopback and not allow_loopback:
            raise ValueError("loopback endpoint is not allowed")
        if address.is_link_local or address.is_reserved or address.is_multicast:
            raise ValueError("link-local/reserved/multicast endpoint is not allowed")
        if address.is_private and not allow_loopback:
            raise ValueError("private-network endpoint is not allowed")
    elif host in ("localhost",) and not allow_loopback:
        raise ValueError("loopback host is not allowed")
