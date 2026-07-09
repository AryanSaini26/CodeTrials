# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 11+12: sensor metrics, load/reliability, and schema migration."""

from __future__ import annotations

from typing import cast

from codetrials.sensor.common import find_forbidden_keys
from codetrials.sensor.metrics import METRIC_FIELDS, build_metrics, render_html
from codetrials.sensor.migration import (
    KNOWN_VERSIONS,
    compatibility_report,
    migrate_events,
)
from codetrials.sensor.reliability import (
    RELIABILITY_CHECKS,
    generate_load_fixture,
    load_test,
    reliability_check,
)


def test_metrics_are_local_demo_and_source_free() -> None:
    metrics = build_metrics({
        "github-events.json": {"event_count": 2},
        "mcp-events.json": {"event_count": 3},
        "agent-traces": {"event_count": 5},
        "privacy-check.json": {"rejected_count": 1},
        "sensor-event-store": "a\nb\nc\n",
        "gateway-sensor-feed.json": {"entry_count": 4},
        "sensor-proof.json": {"x": 1},
    })
    assert metrics["mode"] == "local_demo"
    assert metrics["events_ingested"] == 5
    assert metrics["event_store_entries"] == 3
    assert set(METRIC_FIELDS).issubset(metrics.keys())
    assert find_forbidden_keys(metrics) == []


def test_metrics_html_has_no_revenue_claims() -> None:
    html = render_html(build_metrics({}))
    lowered = html.lower()
    assert "local demo" in lowered
    for banned in ("revenue", "customer metrics", "production metrics"):
        assert banned not in lowered or "not production or customer" in lowered


def test_load_fixture_is_deterministic() -> None:
    assert generate_load_fixture(100) == generate_load_fixture(100)
    assert generate_load_fixture(50).count("\n") == 50


def test_load_test_runs_locally() -> None:
    result = load_test(generate_load_fixture(1000))
    assert result["event_count"] == 1000
    assert result["mode"] == "local_demo"
    assert result["event_store_valid"] is True


def test_reliability_all_checks_pass() -> None:
    result = reliability_check(sample=150)
    assert result["passed"] == result["total"] == len(RELIABILITY_CHECKS)
    assert result["mode"] == "local_demo"
    checks = cast("dict[str, bool]", result["checks"])
    assert all(checks.values())


def test_migration_bumps_version_and_adds_defaults() -> None:
    result = migrate_events([{"schema_version": "1.0", "event_id": "e"}], "1.0", "1.1")
    event = cast("list[dict[str, object]]", result["events"])[0]
    assert event["schema_version"] == "1.1"
    assert event["confidence_bucket"] == "unknown"


def test_migration_rejects_unknown_target() -> None:
    result = migrate_events([{"schema_version": "1.0"}], "1.0", "9.9")
    assert result["state"] == "sensor_schema_invalid"


def test_compatibility_handles_current_old_and_future() -> None:
    report = compatibility_report([
        {"schema_version": "1.0"},
        {"schema_version": "1.1"},
        {"schema_version": "9.9", "weird_future_field": 1},
    ])
    assert "1.0" in KNOWN_VERSIONS
    assert report["compatible"] is False
    assert report["unknown_version_count"] == 1
    assert "weird_future_field" in report["future_fields"]
