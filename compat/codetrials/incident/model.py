"""Privacy-safe incident signal data contract."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import cast

from codetrials.risk.secrets import scan_and_redact

INCIDENT_SCHEMA_VERSION = "1.0"
INCIDENT_ID_PATTERN = re.compile(r"^ctinc_[A-Za-z0-9][A-Za-z0-9_-]{2,}$")

INCIDENT_SOURCES: tuple[str, ...] = (
    "fixture",
    "datadog",
    "prometheus",
    "sentry",
    "pagerduty",
    "rootly",
    "incident_io",
    "opsgenie",
    "slack",
    "jira",
    "linear",
    "github_issues",
    "github_actions",
    "custom",
)
INCIDENT_STATUSES: tuple[str, ...] = (
    "open",
    "investigating",
    "mitigated",
    "resolved",
    "unknown",
)
INCIDENT_SEVERITIES: tuple[str, ...] = ("low", "medium", "high", "critical")
INCIDENT_SIGNAL_CATEGORIES: tuple[str, ...] = (
    "error_rate",
    "latency",
    "auth_failure_rate",
    "payment_failure_rate",
)

_PRIVATE_SUMMARY_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\braw\s+logs?\b", re.IGNORECASE),
    re.compile(r"\bstack\s+trace\b", re.IGNORECASE),
    re.compile(
        r"\bcustomer\s+(?:data|email|emails|name|names|id|ids|record|records)\b",
        re.IGNORECASE,
    ),
    re.compile(r"\bpayment\s+(?:data|card|cards|token|tokens|pan)\b", re.IGNORECASE),
    re.compile(r"\b(?:session|auth|access)\s+token\b", re.IGNORECASE),
)


class IncidentSignalError(ValueError):
    """Raised when an incident signal is invalid or unsafe to persist publicly."""


@dataclass(frozen=True, slots=True)
class IncidentSignal:
    incident_id: str
    schema_version: str
    source: str
    status: str
    severity: str
    started_at: str
    detected_at: str
    resolved_at: str | None
    affected_service_categories: tuple[str, ...]
    signal_categories: tuple[str, ...]
    telemetry_buckets: tuple[str, ...]
    public_safe_summary: str
    raw_private_ref: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "incident_id": self.incident_id,
            "schema_version": self.schema_version,
            "source": self.source,
            "status": self.status,
            "severity": self.severity,
            "started_at": self.started_at,
            "detected_at": self.detected_at,
            "resolved_at": self.resolved_at,
            "affected_service_categories": list(self.affected_service_categories),
            "signal_categories": list(self.signal_categories),
            "telemetry_buckets": list(self.telemetry_buckets),
            "public_safe_summary": self.public_safe_summary,
            "raw_private_ref": self.raw_private_ref,
        }


def load_incident_signal_file(path: Path) -> IncidentSignal:
    try:
        data: object = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise IncidentSignalError(f"{path} is not valid JSON: {error}") from error
    if not isinstance(data, dict):
        raise IncidentSignalError(f"{path} must contain a JSON object")
    payload = cast(Mapping[str, object], data)
    return validate_incident_signal(payload)


def incident_signal_to_json(signal: IncidentSignal) -> str:
    return json.dumps(signal.to_dict(), indent=2, sort_keys=True) + "\n"


def validate_incident_signal(payload: Mapping[str, object]) -> IncidentSignal:
    incident_id = _required_string(payload, "incident_id")
    if INCIDENT_ID_PATTERN.fullmatch(incident_id) is None:
        raise IncidentSignalError("incident_id must start with ctinc_ and be URL-safe")

    schema_version = _required_string(payload, "schema_version")
    if schema_version != INCIDENT_SCHEMA_VERSION:
        raise IncidentSignalError(
            f"schema_version must be {INCIDENT_SCHEMA_VERSION!r}, got {schema_version!r}"
        )

    source = _enum_value(payload, "source", INCIDENT_SOURCES)
    status = _enum_value(payload, "status", INCIDENT_STATUSES)
    severity = _enum_value(payload, "severity", INCIDENT_SEVERITIES)
    started_at = _timestamp_value(payload, "started_at", required=True)
    detected_at = _timestamp_value(payload, "detected_at", required=True)
    assert started_at is not None
    assert detected_at is not None
    resolved_at = _timestamp_value(payload, "resolved_at", required=False)
    affected_service_categories = _string_tuple(payload, "affected_service_categories")
    signal_categories = _string_tuple(payload, "signal_categories")
    if not signal_categories:
        raise IncidentSignalError("signal_categories must contain at least one category")
    unknown_categories = sorted(set(signal_categories).difference(INCIDENT_SIGNAL_CATEGORIES))
    if unknown_categories:
        joined = ", ".join(unknown_categories)
        allowed = ", ".join(INCIDENT_SIGNAL_CATEGORIES)
        raise IncidentSignalError(f"unknown signal_categories: {joined}; allowed: {allowed}")
    telemetry_buckets = _string_tuple(payload, "telemetry_buckets")
    public_safe_summary = _public_summary(payload)
    raw_private_ref = _optional_string(payload, "raw_private_ref")

    return IncidentSignal(
        incident_id=incident_id,
        schema_version=schema_version,
        source=source,
        status=status,
        severity=severity,
        started_at=started_at,
        detected_at=detected_at,
        resolved_at=resolved_at,
        affected_service_categories=affected_service_categories,
        signal_categories=signal_categories,
        telemetry_buckets=telemetry_buckets,
        public_safe_summary=public_safe_summary,
        raw_private_ref=raw_private_ref,
    )


def _required_string(payload: Mapping[str, object], key: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise IncidentSignalError(f"{key} must be a non-empty string")
    return value.strip()


def _optional_string(payload: Mapping[str, object], key: str) -> str | None:
    value = payload.get(key)
    if value is None:
        return None
    if not isinstance(value, str):
        raise IncidentSignalError(f"{key} must be a string when provided")
    stripped = value.strip()
    return stripped or None


def _enum_value(payload: Mapping[str, object], key: str, allowed_values: tuple[str, ...]) -> str:
    value = _required_string(payload, key)
    if value not in allowed_values:
        allowed = ", ".join(allowed_values)
        raise IncidentSignalError(f"{key} must be one of: {allowed}")
    return value


def _timestamp_value(payload: Mapping[str, object], key: str, *, required: bool) -> str | None:
    value = payload.get(key)
    if value is None:
        if required:
            raise IncidentSignalError(f"{key} must be an ISO-8601 timestamp")
        return None
    if not isinstance(value, str) or not value.strip():
        if required:
            raise IncidentSignalError(f"{key} must be an ISO-8601 timestamp")
        return None
    stripped = value.strip()
    try:
        datetime.fromisoformat(stripped.replace("Z", "+00:00"))
    except ValueError as error:
        raise IncidentSignalError(f"{key} must be an ISO-8601 timestamp") from error
    return stripped


def _string_tuple(payload: Mapping[str, object], key: str) -> tuple[str, ...]:
    value = payload.get(key)
    if not isinstance(value, list):
        raise IncidentSignalError(f"{key} must be a list of strings")
    values: list[str] = []
    items = cast(list[object], value)
    for index, item in enumerate(items):
        if not isinstance(item, str) or not item.strip():
            raise IncidentSignalError(f"{key}[{index}] must be a non-empty string")
        values.append(item.strip())
    return tuple(values)


def _public_summary(payload: Mapping[str, object]) -> str:
    summary = _required_string(payload, "public_safe_summary")
    for pattern in _PRIVATE_SUMMARY_PATTERNS:
        if pattern.search(summary):
            raise IncidentSignalError(
                "public_safe_summary must not include raw logs, stack traces, "
                "customer data, payment data, or tokens"
            )
    sanitized = scan_and_redact(summary, "incident.public_safe_summary")
    return sanitized.text
