"""Observability provider adapters (fixture-first).

Imports post-release telemetry from a provider fixture and normalizes it into the public-safe
telemetry model (categories and buckets only). No adapter contacts a real backend by default;
without credentials, adapters operate on fixtures. Raw logs, events, traces, and customer data
are never represented — only signal categories and baseline/current buckets.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import cast

from codetrials.release_assurance.telemetry import (
    TelemetryError,
    TelemetrySummary,
    parse_telemetry,
)

OBSERVABILITY_PROVIDERS: tuple[str, ...] = (
    "prometheus", "datadog", "grafana", "sentry", "honeycomb", "new_relic",
    "github_actions", "custom_json",
)

_TOKEN_ENV: dict[str, str] = {
    "prometheus": "PROMETHEUS_URL",
    "datadog": "DATADOG_API_KEY",
    "grafana": "GRAFANA_TOKEN",
    "sentry": "SENTRY_AUTH_TOKEN",
    "honeycomb": "HONEYCOMB_API_KEY",
    "new_relic": "NEW_RELIC_API_KEY",
    "github_actions": "GITHUB_TOKEN",
    "custom_json": "CODETRIALS_TELEMETRY_TOKEN",
}

# Provider-specific metric name -> our signal category.
_METRIC_CATEGORY: dict[str, str] = {
    "http_error_rate": "error_rate",
    "error_rate": "error_rate",
    "errors": "error_rate",
    "request_latency": "latency",
    "latency": "latency",
    "p95_latency": "latency",
    "availability": "availability",
    "uptime": "availability",
    "auth_failures": "auth_failure_rate",
    "auth_failure_rate": "auth_failure_rate",
    "payment_failures": "payment_failure_rate",
    "payment_failure_rate": "payment_failure_rate",
    "issues": "security_validation_regression",
    "security_regression": "security_validation_regression",
}


class ObservabilityError(ValueError):
    pass


def list_providers() -> tuple[str, ...]:
    return OBSERVABILITY_PROVIDERS


def doctor() -> list[dict[str, object]]:
    statuses: list[dict[str, object]] = []
    for provider in OBSERVABILITY_PROVIDERS:
        env = _TOKEN_ENV.get(provider, "")
        has_token = bool(os.environ.get(env)) if env else False
        statuses.append({
            "provider": provider,
            "mode": "live" if has_token else "fixture",
            "detail": (f"{env} set; live import still disabled by default" if has_token
                       else f"no {env} set; fixture mode"),
        })
    return statuses


def _normalize_metrics(provider: str, payload: dict[str, object]) -> dict[str, object]:
    metrics = payload.get("metrics")
    signals: list[dict[str, object]] = []
    if isinstance(metrics, list):
        for raw in cast("list[object]", metrics):
            record = cast("dict[str, object]", raw) if isinstance(raw, dict) else {}
            name = str(record.get("name", record.get("category", "")))
            category = _METRIC_CATEGORY.get(name, name if name in _METRIC_CATEGORY.values()
                                            else "error_rate")
            signals.append({
                "category": category,
                "baseline_bucket": str(record.get("baseline_bucket", "low")),
                "current_bucket": str(record.get("current_bucket", "low")),
                "trend": str(record.get("trend", "unknown")),
            })
    return {
        "telemetry_id": f"cttel_{provider}",
        "schema_version": "1.0",
        "release_candidate_id": str(payload.get("release_candidate_id", "latest")),
        "source": provider if provider in ("datadog", "prometheus", "sentry",
                                           "github_actions") else "custom",
        "window": str(payload.get("window", "15m")),
        "signals": signals,
    }


def import_telemetry(provider: str, payload: dict[str, object]) -> TelemetrySummary:
    normalized = provider.replace("-", "_")
    if normalized not in OBSERVABILITY_PROVIDERS:
        raise ObservabilityError(
            f"unknown provider: {provider}; expected one of "
            f"{', '.join(OBSERVABILITY_PROVIDERS)}")
    if normalized == "custom_json":
        # custom_json uses the telemetry model directly.
        try:
            return parse_telemetry(payload)
        except TelemetryError as error:
            raise ObservabilityError(str(error)) from error
    return parse_telemetry(_normalize_metrics(normalized, payload))


def import_telemetry_file(provider: str, path: Path) -> TelemetrySummary:
    if not path.is_file():
        raise ObservabilityError(f"no such file: {path}")
    payload = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    return import_telemetry(provider, payload)
