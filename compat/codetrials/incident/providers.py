"""Fixture-first incident management provider registry."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from codetrials.incident.adapters import ingest_incident
from codetrials.incident.model import IncidentSignal, incident_signal_to_json

INCIDENT_PROVIDERS: tuple[str, ...] = (
    "pagerduty",
    "rootly",
    "incident_io",
    "opsgenie",
    "slack",
    "jira",
    "linear",
    "github_issues",
    "custom_json",
)

_PROVIDER_ADAPTERS: dict[str, str] = {
    "pagerduty": "pagerduty_incident",
    "rootly": "rootly_incident",
    "incident_io": "incident_io_incident",
    "opsgenie": "opsgenie_incident",
    "slack": "slack_incident",
    "jira": "jira_incident",
    "linear": "linear_incident",
    "github_issues": "github_issues_incident",
    "custom_json": "custom_json",
}

_TOKEN_ENV: dict[str, str] = {
    "pagerduty": "PAGERDUTY_API_TOKEN",
    "rootly": "ROOTLY_API_TOKEN",
    "incident_io": "INCIDENT_IO_API_TOKEN",
    "opsgenie": "OPSGENIE_API_TOKEN",
    "slack": "SLACK_BOT_TOKEN",
    "jira": "JIRA_API_TOKEN",
    "linear": "LINEAR_API_KEY",
    "github_issues": "GITHUB_TOKEN",
    "custom_json": "CODETRIALS_INCIDENT_CUSTOM_TOKEN",
}


class IncidentProviderError(ValueError):
    """Raised when provider fixtures cannot be generated."""


@dataclass(frozen=True, slots=True)
class IncidentProviderStatus:
    provider: str
    fixture_available: bool
    live_available: bool
    detail: str

    def to_dict(self) -> dict[str, object]:
        return {
            "provider": self.provider,
            "fixture_available": self.fixture_available,
            "live_available": self.live_available,
            "detail": self.detail,
        }


def list_providers() -> tuple[str, ...]:
    return INCIDENT_PROVIDERS


def doctor_providers() -> tuple[IncidentProviderStatus, ...]:
    statuses: list[IncidentProviderStatus] = []
    for provider in INCIDENT_PROVIDERS:
        env = _TOKEN_ENV[provider]
        token_present = bool(os.environ.get(env))
        detail = (
            f"{env} set, but live provider mutation is disabled in v1.7 fixture mode"
            if token_present
            else f"no {env} set; fixture generation is available"
        )
        statuses.append(
            IncidentProviderStatus(
                provider=provider,
                fixture_available=True,
                live_available=False,
                detail=detail,
            )
        )
    return tuple(statuses)


def provider_fixture(provider: str) -> IncidentSignal:
    normalized = provider.replace("-", "_")
    adapter = _PROVIDER_ADAPTERS.get(normalized)
    if adapter is None:
        expected = ", ".join(INCIDENT_PROVIDERS)
        raise IncidentProviderError(
            f"unknown incident provider: {provider}; expected one of {expected}"
        )
    if normalized == "custom_json":
        payload = {
            "incident_id": "ctinc_custom_provider_fixture",
            "schema_version": "1.0",
            "source": "custom",
            "status": "investigating",
            "severity": "medium",
            "started_at": "2026-06-30T16:00:00Z",
            "detected_at": "2026-06-30T16:03:00Z",
            "resolved_at": None,
            "affected_service_categories": ["payments"],
            "signal_categories": ["error_rate"],
            "telemetry_buckets": ["fixture-provider-custom-json"],
            "public_safe_summary": "Custom JSON incident fixture for provider integration.",
            "raw_private_ref": None,
        }
    else:
        payload = _provider_payload(normalized)
    try:
        return ingest_incident(adapter, payload)
    except ValueError as error:
        raise IncidentProviderError(str(error)) from error


def write_provider_fixture(provider: str, out: Path) -> Path:
    signal = provider_fixture(provider)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(incident_signal_to_json(signal), encoding="utf-8")
    return out


def _provider_payload(provider: str) -> dict[str, object]:
    service = "payments" if provider in {"pagerduty", "rootly", "incident_io"} else "api"
    category = "payment" if service == "payments" else "error"
    return {
        "id": f"{provider}-fixture-001",
        "title": f"{provider.replace('_', ' ')} fixture incident",
        "status": "investigating",
        "severity": "high",
        "service": service,
        "labels": {"service": service, "category": category},
        "created_at": "2026-06-30T16:00:00Z",
        "detected_at": "2026-06-30T16:03:00Z",
        "raw_private_ref": None,
    }
