"""Tests for observability provider adapters (Phase 20)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from codetrials.release_assurance.observability import (
    OBSERVABILITY_PROVIDERS,
    ObservabilityError,
    doctor,
    import_telemetry,
    import_telemetry_file,
    list_providers,
)

_TEL = Path(__file__).resolve().parents[1] / "fixtures" / "releases" / "telemetry"


def test_registry() -> None:
    for expected in ("prometheus", "datadog", "sentry", "custom_json"):
        assert expected in list_providers()
    assert len(OBSERVABILITY_PROVIDERS) == 8


def test_custom_json_import() -> None:
    summary = import_telemetry_file("custom_json", _TEL / "payment-regression.json")
    assert "payment_failure_rate" in summary.regressed_categories()


def test_prometheus_import() -> None:
    summary = import_telemetry_file("prometheus", _TEL / "prometheus-metrics.json")
    assert summary.source == "prometheus"
    categories = {s.category for s in summary.signals}
    assert "error_rate" in categories
    assert "latency" in categories


def test_sentry_import_maps_issues() -> None:
    summary = import_telemetry_file("sentry", _TEL / "sentry-issues.json")
    assert "security_validation_regression" in {s.category for s in summary.signals}


def test_datadog_healthy() -> None:
    summary = import_telemetry_file("datadog", _TEL / "datadog-metrics.json")
    assert summary.regressed_categories() == ()


def test_unknown_provider() -> None:
    with pytest.raises(ObservabilityError, match="unknown provider"):
        import_telemetry("nope", {"metrics": []})


def test_doctor_default_fixture(monkeypatch: pytest.MonkeyPatch) -> None:
    for env in ("DATADOG_API_KEY", "SENTRY_AUTH_TOKEN", "PROMETHEUS_URL"):
        monkeypatch.delenv(env, raising=False)
    statuses = {s["provider"]: s for s in doctor()}
    assert statuses["datadog"]["mode"] == "fixture"


def test_public_safe() -> None:
    summary = import_telemetry_file("prometheus", _TEL / "prometheus-metrics.json")
    blob = json.dumps(summary.to_dict())
    for forbidden in ("https://", "customer", "raw_log", "api_key"):
        assert forbidden not in blob
