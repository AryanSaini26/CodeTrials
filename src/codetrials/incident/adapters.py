"""Fixture-first incident ingestion adapters."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.incident.model import (
    INCIDENT_SIGNAL_CATEGORIES,
    IncidentSignal,
    IncidentSignalError,
    validate_incident_signal,
)

INCIDENT_ADAPTERS: tuple[str, ...] = (
    "fixture",
    "custom_json",
    "prometheus_alert",
    "datadog_event",
    "sentry_issue",
    "pagerduty_incident",
    "rootly_incident",
    "incident_io_incident",
    "opsgenie_incident",
    "slack_incident",
    "jira_incident",
    "linear_incident",
    "github_issues_incident",
    "github_actions_failure",
)

_TOKEN_ENV: dict[str, str] = {
    "fixture": "",
    "custom_json": "CODETRIALS_INCIDENT_CUSTOM_TOKEN",
    "prometheus_alert": "PROMETHEUS_URL",
    "datadog_event": "DATADOG_API_KEY",
    "sentry_issue": "SENTRY_AUTH_TOKEN",
    "pagerduty_incident": "PAGERDUTY_API_TOKEN",
    "rootly_incident": "ROOTLY_API_TOKEN",
    "incident_io_incident": "INCIDENT_IO_API_TOKEN",
    "opsgenie_incident": "OPSGENIE_API_TOKEN",
    "slack_incident": "SLACK_BOT_TOKEN",
    "jira_incident": "JIRA_API_TOKEN",
    "linear_incident": "LINEAR_API_KEY",
    "github_issues_incident": "GITHUB_TOKEN",
    "github_actions_failure": "GITHUB_TOKEN",
}

_PROVIDER_SOURCE: dict[str, str] = {
    "fixture": "fixture",
    "custom_json": "custom",
    "prometheus_alert": "prometheus",
    "datadog_event": "datadog",
    "sentry_issue": "sentry",
    "pagerduty_incident": "pagerduty",
    "rootly_incident": "rootly",
    "incident_io_incident": "incident_io",
    "opsgenie_incident": "opsgenie",
    "slack_incident": "slack",
    "jira_incident": "jira",
    "linear_incident": "linear",
    "github_issues_incident": "github_issues",
    "github_actions_failure": "github_actions",
}

_SEVERITY_ALIASES: dict[str, str] = {
    "info": "low",
    "warning": "medium",
    "warn": "medium",
    "minor": "low",
    "major": "high",
    "error": "high",
    "fatal": "critical",
    "sev1": "critical",
    "sev2": "high",
    "sev3": "medium",
    "sev4": "low",
    "p1": "critical",
    "p2": "high",
    "p3": "medium",
    "p4": "low",
}

_STATUS_ALIASES: dict[str, str] = {
    "acknowledged": "investigating",
    "active": "open",
    "completed": "resolved",
    "firing": "open",
    "fixed": "resolved",
    "investigating": "investigating",
    "mitigated": "mitigated",
    "open": "open",
    "resolved": "resolved",
    "started": "investigating",
    "triggered": "open",
    "unresolved": "investigating",
}

_CATEGORY_ALIASES: dict[str, str] = {
    "auth": "auth_failure_rate",
    "auth_failure_rate": "auth_failure_rate",
    "authentication": "auth_failure_rate",
    "checkout": "payment_failure_rate",
    "error": "error_rate",
    "error_rate": "error_rate",
    "errors": "error_rate",
    "failure": "error_rate",
    "http_error_rate": "error_rate",
    "latency": "latency",
    "p95_latency": "latency",
    "payment": "payment_failure_rate",
    "payment_failure_rate": "payment_failure_rate",
    "payment_failures": "payment_failure_rate",
    "request_latency": "latency",
    "test": "error_rate",
    "workflow": "error_rate",
}


class IncidentAdapterError(ValueError):
    """Raised when an incident adapter cannot import a fixture payload."""


@dataclass(frozen=True, slots=True)
class IncidentAdapterStatus:
    adapter: str
    available: bool
    mode: str
    detail: str

    def to_dict(self) -> dict[str, object]:
        return {
            "adapter": self.adapter,
            "available": self.available,
            "mode": self.mode,
            "detail": self.detail,
        }


def list_adapters() -> tuple[str, ...]:
    return INCIDENT_ADAPTERS


def doctor() -> list[IncidentAdapterStatus]:
    statuses: list[IncidentAdapterStatus] = []
    for adapter in INCIDENT_ADAPTERS:
        env = _TOKEN_ENV[adapter]
        has_token = bool(os.environ.get(env)) if env else False
        detail = (
            "fixture files are always supported"
            if not env
            else (
                f"{env} set; live calls are not enabled in v1.7 fixture mode"
                if has_token
                else f"no {env} set; fixture import is available"
            )
        )
        statuses.append(
            IncidentAdapterStatus(
                adapter=adapter,
                available=True,
                mode="live-token-present" if has_token else "fixture",
                detail=detail,
            )
        )
    return statuses


def ingest_incident_file(adapter: str, path: Path) -> IncidentSignal:
    if not path.is_file():
        raise IncidentAdapterError(f"no such incident fixture: {path}")
    try:
        data: object = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise IncidentAdapterError(f"{path} is not valid JSON: {error}") from error
    if not isinstance(data, dict):
        raise IncidentAdapterError(f"{path} must contain a JSON object")
    payload = cast(Mapping[str, object], data)
    return ingest_incident(adapter, payload)


def ingest_incident(adapter: str, payload: Mapping[str, object]) -> IncidentSignal:
    normalized = adapter.replace("-", "_")
    if normalized not in INCIDENT_ADAPTERS:
        expected = ", ".join(INCIDENT_ADAPTERS)
        raise IncidentAdapterError(
            f"unknown incident adapter: {adapter}; expected one of {expected}"
        )
    try:
        if normalized in {"fixture", "custom_json"}:
            return _direct_signal(normalized, payload)
        return validate_incident_signal(_normalize_provider_payload(normalized, payload))
    except IncidentSignalError as error:
        raise IncidentAdapterError(str(error)) from error


def _direct_signal(adapter: str, payload: Mapping[str, object]) -> IncidentSignal:
    normalized = dict(payload)
    if adapter == "custom_json":
        normalized["source"] = "custom"
    else:
        normalized.setdefault("source", "fixture")
    return validate_incident_signal(normalized)


def _normalize_provider_payload(adapter: str, payload: Mapping[str, object]) -> dict[str, object]:
    service = _string(payload, "service", "service_category", default="unknown")
    title = _first_string(
        payload,
        ("title", "summary", "name", "alertname", "incident_title", "workflow"),
        default=f"{adapter.replace('_', ' ')} fixture incident",
    )
    started_at = _first_string(
        payload,
        ("started_at", "created_at", "triggered_at", "fired_at", "run_started_at"),
        default="2026-06-30T00:00:00Z",
    )
    detected_at = _first_string(
        payload,
        ("detected_at", "created_at", "triggered_at", "fired_at", "run_completed_at"),
        default=started_at,
    )
    resolved_at = _optional_first_string(payload, ("resolved_at", "ended_at", "recovered_at"))
    raw_status = _first_string(
        payload,
        ("status", "state", "alert_status", "conclusion"),
        default="",
    )
    raw_severity = _first_string(
        payload,
        ("severity", "priority", "urgency", "level"),
        default="medium",
    )
    labels = _mapping(payload.get("labels"))
    if labels:
        raw_status = raw_status or _string(labels, "status", default="")
        raw_severity = raw_severity or _string(labels, "severity", default="")
        service = service if service != "unknown" else _string(labels, "service", default=service)
    categories = _categories(payload, adapter, service, title)
    status = _status(raw_status, adapter)
    severity = _severity(raw_severity, payload, adapter)
    incident_id = _incident_id(adapter, payload, title)
    return {
        "incident_id": incident_id,
        "schema_version": "1.0",
        "source": _PROVIDER_SOURCE[adapter],
        "status": status,
        "severity": severity,
        "started_at": started_at,
        "detected_at": detected_at,
        "resolved_at": resolved_at,
        "affected_service_categories": [service],
        "signal_categories": categories,
        "telemetry_buckets": _buckets(payload, adapter, status, severity),
        "public_safe_summary": f"{title} ({_PROVIDER_SOURCE[adapter]} fixture; {status}).",
        "raw_private_ref": _optional_first_string(payload, ("raw_private_ref", "url", "html_url")),
    }


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, dict):
        return cast(Mapping[str, object], value)
    return {}


def _string(payload: Mapping[str, object], *keys: str, default: str) -> str:
    for key in keys:
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return default


def _first_string(payload: Mapping[str, object], keys: tuple[str, ...], *, default: str) -> str:
    return _string(payload, *keys, default=default)


def _optional_first_string(payload: Mapping[str, object], keys: tuple[str, ...]) -> str | None:
    for key in keys:
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _status(raw_status: str, adapter: str) -> str:
    lowered = raw_status.lower().strip()
    if adapter == "github_actions_failure" and lowered in {"failure", "cancelled", "timed_out"}:
        return "open"
    return _STATUS_ALIASES.get(lowered, "unknown" if not lowered else "investigating")


def _severity(raw_severity: str, payload: Mapping[str, object], adapter: str) -> str:
    lowered = raw_severity.lower().strip()
    if adapter == "github_actions_failure":
        return "medium"
    value = _SEVERITY_ALIASES.get(lowered, lowered)
    if value in {"low", "medium", "high", "critical"}:
        return value
    if str(payload.get("priority", "")).lower() in {"p1", "sev1"}:
        return "critical"
    return "medium"


def _categories(
    payload: Mapping[str, object],
    adapter: str,
    service: str,
    title: str,
) -> list[str]:
    raw_values: list[str] = [adapter, service, title]
    for key in ("category", "metric", "metric_name", "signal", "check_name", "reason"):
        value = payload.get(key)
        if isinstance(value, str):
            raw_values.append(value)
    metrics = payload.get("metrics")
    if isinstance(metrics, list):
        for item in cast(list[object], metrics):
            if isinstance(item, dict):
                metric = _string(cast(Mapping[str, object], item), "name", "category", default="")
                raw_values.append(metric)
    categories: list[str] = []
    for raw in raw_values:
        normalized = _category_from_text(raw)
        if normalized in INCIDENT_SIGNAL_CATEGORIES and normalized not in categories:
            categories.append(normalized)
    if not categories:
        categories.append("error_rate")
    return categories


def _category_from_text(text: str) -> str | None:
    lowered = text.lower().strip()
    if "latency" in lowered:
        return "latency"
    if "auth" in lowered or "authentication" in lowered:
        return "auth_failure_rate"
    if "payment" in lowered:
        return "payment_failure_rate"
    if "error" in lowered or "failure" in lowered:
        return "error_rate"
    direct = _CATEGORY_ALIASES.get(lowered)
    if direct is not None:
        return direct
    for marker, category in _CATEGORY_ALIASES.items():
        if marker in lowered:
            return category
    return None


def _buckets(
    payload: Mapping[str, object],
    adapter: str,
    status: str,
    severity: str,
) -> list[str]:
    buckets: list[str] = [f"{adapter}:{status}", f"severity:{severity}"]
    for key in ("window", "environment", "workflow", "job"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            buckets.append(f"{key}:{value.strip()}")
    return buckets


def _incident_id(adapter: str, payload: Mapping[str, object], title: str) -> str:
    value = _optional_first_string(
        payload,
        ("incident_id", "id", "dedup_key", "issue_id", "run_id", "alert_id"),
    )
    if value and value.startswith("ctinc_"):
        return value
    slug = re.sub(r"[^A-Za-z0-9]+", "_", value or title).strip("_").lower()
    if not slug:
        slug = adapter
    return f"ctinc_{adapter}_{slug[:48]}"
