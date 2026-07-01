"""Deterministic public-safe incident demo fixture generator."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.incident import build_attribution, link_release_records
from codetrials.incident.model import IncidentSignal, incident_signal_to_json

DEMO_FIXTURE_SCENARIOS: tuple[str, ...] = (
    "ai-payment-regression",
    "ai-auth-regression",
    "ai-latency-regression",
    "ai-dependency-runtime-failure",
    "missing-monitor-delayed-detection",
    "feature-flag-misconfiguration",
    "unrelated-incident",
    "insufficient-evidence",
    "successful-rollback",
    "failed-recovery",
)


@dataclass(frozen=True, slots=True)
class IncidentDemoFixture:
    scenario: str
    incident: IncidentSignal
    release: dict[str, object] | None
    telemetry_summary: dict[str, object]
    expected_attribution: dict[str, object]

    def to_dict(self) -> dict[str, object]:
        return {
            "scenario": self.scenario,
            "incident": self.incident.to_dict(),
            "release": self.release,
            "telemetry_summary": dict(self.telemetry_summary),
            "expected_attribution": dict(self.expected_attribution),
        }


def list_demo_fixture_scenarios() -> tuple[str, ...]:
    return DEMO_FIXTURE_SCENARIOS


def build_demo_fixture(scenario: str) -> IncidentDemoFixture:
    if scenario not in DEMO_FIXTURE_SCENARIOS:
        raise ValueError(f"unknown incident demo fixture scenario: {scenario}")
    incident, release, telemetry = _scenario_payload(scenario)
    expected = _expected_attribution(incident, release)
    return IncidentDemoFixture(
        scenario=scenario,
        incident=incident,
        release=release,
        telemetry_summary=telemetry,
        expected_attribution=expected,
    )


def write_demo_fixture(scenario: str, out_dir: Path) -> Path:
    fixture = build_demo_fixture(scenario)
    target = out_dir / scenario
    target.mkdir(parents=True, exist_ok=True)
    (target / "incident.json").write_text(incident_signal_to_json(fixture.incident),
                                          encoding="utf-8")
    if fixture.release is not None:
        (target / "release.json").write_text(
            _json(fixture.release),
            encoding="utf-8",
        )
    (target / "telemetry-summary.json").write_text(
        _json(fixture.telemetry_summary),
        encoding="utf-8",
    )
    (target / "expected-attribution.json").write_text(
        _json(fixture.expected_attribution),
        encoding="utf-8",
    )
    (target / "README.md").write_text(_readme(fixture), encoding="utf-8")
    return target


def _expected_attribution(
    incident: IncidentSignal,
    release: dict[str, object] | None,
) -> dict[str, object]:
    linkage = link_release_records(incident, (release,)) if release is not None else None
    attribution = build_attribution(incident, linkage)
    return {
        "incident_id": incident.incident_id,
        "classification": attribution.classification,
        "confidence": attribution.confidence,
        "reason_codes": list(attribution.reason_codes),
        "limitations": list(attribution.limitations),
    }


def _scenario_payload(
    scenario: str,
) -> tuple[IncidentSignal, dict[str, object] | None, dict[str, object]]:
    mapping = {
        "ai-payment-regression": (
            _signal("ctinc_demo_ai_payment", "high", ("payments", "checkout"),
                    ("error_rate", "payment_failure_rate"), ("payment-errors-high",)),
            _release("ctrel_payment_ai_001", ("payments", "checkout"),
                     ("error_rate", "payment_failure_rate")),
        ),
        "ai-auth-regression": (
            _signal("ctinc_demo_ai_auth", "critical", ("auth", "admin"),
                    ("auth_failure_rate", "error_rate"), ("auth-failures-high",)),
            _release("ctrel_auth_ai_001", ("auth", "admin"),
                     ("auth_failure_rate", "error_rate")),
        ),
        "ai-latency-regression": (
            _signal("ctinc_demo_ai_latency", "medium", ("api",), ("latency",),
                    ("latency-high",)),
            _release("ctrel_latency_ai_001", ("api",), ("latency",)),
        ),
        "ai-dependency-runtime-failure": (
            _signal("ctinc_demo_dependency_runtime", "high", ("dependency", "api"),
                    ("error_rate",), ("dependency-runtime-failure",)),
            _release("ctrel_dependency_ai_001", ("dependency", "api"), ("error_rate",)),
        ),
        "missing-monitor-delayed-detection": (
            _signal("ctinc_demo_missing_monitor", "medium", ("api",), ("latency",),
                    ("delayed-detection",)),
            _release("ctrel_missing_monitor_ai_001", ("api",), ()),
        ),
        "feature-flag-misconfiguration": (
            _signal("ctinc_demo_feature_flag", "medium", ("configuration", "checkout"),
                    ("error_rate",), ("feature-flag-misconfiguration",)),
            _release("ctrel_feature_flag_ai_001", ("configuration", "checkout"),
                     ("error_rate",)),
        ),
        "unrelated-incident": (
            _signal("ctinc_demo_unrelated", "medium", ("payments",),
                    ("payment_failure_rate",), ("payment-errors-medium",)),
            _release("ctrel_docs_ai_002", ("docs",), ("latency",), outcome="healthy"),
        ),
        "insufficient-evidence": (
            _signal("ctinc_demo_insufficient", "medium", ("api",), ("error_rate",),
                    ("evidence-missing",)),
            {"release_candidate_id": "ctrel_unknown_003", "evidence_complete": False},
        ),
        "successful-rollback": (
            _signal("ctinc_demo_successful_rollback", "high", ("payments",),
                    ("payment_failure_rate",), ("rollback-succeeded",),
                    status="resolved", resolved_at="2026-06-30T16:20:00Z"),
            _release("ctrel_payment_ai_001", ("payments",), ("payment_failure_rate",)),
        ),
        "failed-recovery": (
            _signal("ctinc_demo_failed_recovery", "high", ("payments",),
                    ("payment_failure_rate",), ("regression-still-failing",)),
            _release("ctrel_payment_ai_001", ("payments",), ("payment_failure_rate",)),
        ),
    }
    incident, release = cast(
        "tuple[IncidentSignal, dict[str, object] | None]",
        mapping[scenario],
    )
    telemetry: dict[str, object] = {
        "scenario": scenario,
        "source": "codetrials_demo_fixture",
        "signal_categories": list(incident.signal_categories),
        "telemetry_buckets": list(incident.telemetry_buckets),
        "status": incident.status,
        "note": "public-safe local demo telemetry summary with bucketed data only",
    }
    return incident, release, telemetry


def _signal(
    incident_id: str,
    severity: str,
    services: tuple[str, ...],
    signal_categories: tuple[str, ...],
    telemetry_buckets: tuple[str, ...],
    *,
    status: str = "open",
    resolved_at: str | None = None,
) -> IncidentSignal:
    return IncidentSignal(
        incident_id=incident_id,
        schema_version="1.0",
        source="fixture",
        status=status,
        severity=severity,
        started_at="2026-06-30T16:00:00Z",
        detected_at="2026-06-30T16:03:00Z",
        resolved_at=resolved_at,
        affected_service_categories=services,
        signal_categories=signal_categories,
        telemetry_buckets=telemetry_buckets,
        public_safe_summary=f"Public-safe deterministic demo incident for {incident_id}.",
        raw_private_ref=None,
    )


def _release(
    release_id: str,
    services: tuple[str, ...],
    monitors: tuple[str, ...],
    *,
    evidence_complete: bool = True,
    outcome: str = "degraded",
) -> dict[str, object]:
    return {
        "release_candidate_id": release_id,
        "released_at": "2026-06-30T15:55:00Z",
        "service_categories": list(services),
        "monitor_categories": list(monitors),
        "change_type": "ai_generated",
        "agent_category": "codex",
        "evidence_complete": evidence_complete,
        "outcome": outcome,
    }


def _json(payload: dict[str, object]) -> str:
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def _readme(fixture: IncidentDemoFixture) -> str:
    release_note = "included" if fixture.release is not None else "not included"
    return (
        f"# Incident demo fixture: {fixture.scenario}\n\n"
        "This directory is generated deterministically by CodeTrials for local demos.\n\n"
        "- `incident.json`: public-safe incident signal\n"
        f"- `release.json`: linked release evidence ({release_note})\n"
        "- `telemetry-summary.json`: bucketed demo telemetry summary\n"
        "- `expected-attribution.json`: expected attribution class and reason codes\n\n"
        "Only bucketed public-safe data is included; private operational data is omitted.\n"
    )
