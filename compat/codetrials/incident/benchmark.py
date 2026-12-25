"""Incident forensics benchmark suite.

Runs the public-safe incident pipeline over deterministic local/demo scenarios. Results are
explicitly labeled local fixtures and do not claim real-world attribution, recovery, or
operational performance.
"""

from __future__ import annotations

import html
import json
from dataclasses import dataclass
from typing import Literal

from codetrials.incident import (
    build_attribution,
    build_incident_impact,
    build_recovery_plan,
    classify_incident_failure,
    link_release_records,
    verify_recovery,
)
from codetrials.incident.model import IncidentSignal

INCIDENT_BENCHMARK_SUITES: tuple[str, ...] = ("ai-release-incident-mvp", "all")

ExpectedClass = Literal[
    "ai_change_supported",
    "unrelated",
    "needs_more_evidence",
    "recovered",
    "recovery_failed",
]


@dataclass(frozen=True, slots=True)
class IncidentBenchmarkCase:
    scenario: str
    attribution_classification: str
    failure_mode: str
    recovery_status: str
    expected_class: str
    actual_class: str
    matched: bool
    demo_note: str

    def to_dict(self) -> dict[str, object]:
        return {
            "scenario": self.scenario,
            "attribution_classification": self.attribution_classification,
            "failure_mode": self.failure_mode,
            "recovery_status": self.recovery_status,
            "expected_class": self.expected_class,
            "actual_class": self.actual_class,
            "matched": self.matched,
            "demo_note": self.demo_note,
        }


@dataclass(frozen=True, slots=True)
class _Scenario:
    name: str
    signal: IncidentSignal
    release: dict[str, object]
    expected_class: ExpectedClass


def run_incident_benchmark(suite: str) -> list[IncidentBenchmarkCase]:
    if suite == "latest":
        suite = "all"
    if suite not in INCIDENT_BENCHMARK_SUITES:
        raise ValueError(f"unknown incident benchmark suite: {suite}")
    return [_run_scenario(scenario) for scenario in _scenarios()]


def incident_benchmark_report_html(suite: str, cases: list[IncidentBenchmarkCase]) -> str:
    matched = sum(1 for case in cases if case.matched)
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(case.scenario)}</td>"
        f"<td>{html.escape(case.attribution_classification)}</td>"
        f"<td>{html.escape(case.failure_mode)}</td>"
        f"<td>{html.escape(case.recovery_status)}</td>"
        f"<td>{html.escape(case.expected_class)}</td>"
        f"<td>{'yes' if case.matched else 'no'}</td>"
        "</tr>"
        for case in cases
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Incident benchmark</title></head><body>"
        f"<h1>CodeTrials incident benchmark — {html.escape(suite)}</h1>"
        f"<p>{matched}/{len(cases)} scenarios matched their expected class "
        "(local fixtures; demo data).</p>"
        "<table border='1' cellpadding='6'><tr><th>Scenario</th><th>Attribution</th>"
        "<th>Failure mode</th><th>Recovery</th><th>Expected</th><th>Matched</th></tr>"
        f"{rows}</table>"
        "<p><em>Local fixture results only; no raw logs, source, secrets, customer data, "
        "or production metrics are included.</em></p>"
        "</body></html>\n"
    )


def incident_benchmark_results_json(cases: list[IncidentBenchmarkCase]) -> str:
    return json.dumps([case.to_dict() for case in cases], indent=2, sort_keys=True) + "\n"


def _run_scenario(scenario: _Scenario) -> IncidentBenchmarkCase:
    linkage = link_release_records(scenario.signal, (scenario.release,))
    attribution = build_attribution(scenario.signal, linkage)
    classification = classify_incident_failure(
        scenario.signal,
        linkage=linkage,
        attribution=attribution,
    )
    impact = build_incident_impact(scenario.signal, classification=classification)
    plan = build_recovery_plan(
        scenario.signal,
        linkage=linkage,
        classification=classification,
        impact=impact,
        attribution=attribution,
    )
    recovery = verify_recovery(
        scenario.signal,
        plan=plan,
        linkage=linkage,
        classification=classification,
        impact=impact,
    )
    actual = _actual_class(attribution.classification, recovery.recovered, recovery.blocking)
    return IncidentBenchmarkCase(
        scenario=scenario.name,
        attribution_classification=attribution.classification,
        failure_mode=classification.primary_category,
        recovery_status=recovery.status,
        expected_class=scenario.expected_class,
        actual_class=actual,
        matched=actual == scenario.expected_class,
        demo_note="local/demo fixture; no production data or private telemetry",
    )


def _actual_class(attribution: str, recovered: bool, recovery_blocking: bool) -> ExpectedClass:
    if recovery_blocking:
        return "recovery_failed"
    if recovered:
        return "recovered"
    if attribution == "insufficient_evidence":
        return "needs_more_evidence"
    if attribution == "unlikely":
        return "unrelated"
    return "ai_change_supported"


def _scenarios() -> tuple[_Scenario, ...]:
    return (
        _Scenario(
            "ai-payment-regression",
            _signal(
                "ctinc_bench_ai_payment",
                "high",
                ("payments", "checkout"),
                ("error_rate", "payment_failure_rate"),
                ("payment-errors-high", "checkout-release-window"),
            ),
            _release("ctrel_payment_ai_001", ("payments", "checkout"),
                     ("error_rate", "payment_failure_rate")),
            "recovered",
        ),
        _Scenario(
            "ai-auth-regression",
            _signal(
                "ctinc_bench_ai_auth",
                "critical",
                ("auth", "admin"),
                ("auth_failure_rate", "error_rate"),
                ("auth-failures-high", "release-window"),
            ),
            _release("ctrel_auth_ai_001", ("auth", "admin"),
                     ("auth_failure_rate", "error_rate")),
            "recovered",
        ),
        _Scenario(
            "missing-monitor-delayed-detection",
            _signal(
                "ctinc_bench_missing_monitor",
                "medium",
                ("api",),
                ("latency",),
                ("delayed-detection",),
            ),
            _release("ctrel_api_ai_001", ("api",), ()),
            "ai_change_supported",
        ),
        _Scenario(
            "validation-gap-regression",
            _signal(
                "ctinc_bench_validation_gap",
                "high",
                ("checkout",),
                ("error_rate",),
                ("validation-gap",),
            ),
            _release("ctrel_validation_gap_ai_001", ("checkout",), ("error_rate",),
                     evidence_complete=False),
            "needs_more_evidence",
        ),
        _Scenario(
            "dependency-runtime-failure",
            _signal(
                "ctinc_bench_dependency_runtime",
                "high",
                ("dependency", "api"),
                ("error_rate",),
                ("dependency-runtime-failure",),
            ),
            _release("ctrel_dependency_ai_001", ("dependency", "api"), ("error_rate",)),
            "recovered",
        ),
        _Scenario(
            "feature-flag-misconfiguration",
            _signal(
                "ctinc_bench_feature_flag",
                "medium",
                ("configuration", "checkout"),
                ("error_rate",),
                ("feature-flag-misconfiguration",),
            ),
            _release("ctrel_feature_flag_ai_001", ("configuration", "checkout"),
                     ("error_rate",)),
            "recovered",
        ),
        _Scenario(
            "unrelated-incident-ai-change-unlikely",
            _signal(
                "ctinc_bench_unrelated",
                "medium",
                ("payments",),
                ("payment_failure_rate",),
                ("payment-errors-medium",),
            ),
            _release("ctrel_docs_ai_002", ("docs",), ("latency",), outcome="healthy"),
            "unrelated",
        ),
        _Scenario(
            "insufficient-evidence",
            _signal(
                "ctinc_bench_insufficient",
                "medium",
                ("api",),
                ("error_rate",),
                ("evidence-missing",),
            ),
            {"release_candidate_id": "ctrel_unknown_003", "evidence_complete": False},
            "needs_more_evidence",
        ),
        _Scenario(
            "successful-rollback-recovery",
            _signal(
                "ctinc_bench_successful_rollback",
                "high",
                ("payments",),
                ("payment_failure_rate",),
                ("rollback-succeeded",),
                status="resolved",
                resolved_at="2026-06-30T16:20:00Z",
            ),
            _release("ctrel_payment_ai_001", ("payments",), ("payment_failure_rate",)),
            "recovered",
        ),
        _Scenario(
            "failed-recovery-regression-persists",
            _signal(
                "ctinc_bench_failed_recovery",
                "high",
                ("payments",),
                ("payment_failure_rate",),
                ("regression-still-failing",),
            ),
            _release("ctrel_payment_ai_001", ("payments",), ("payment_failure_rate",)),
            "recovery_failed",
        ),
    )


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
        public_safe_summary=f"Public-safe benchmark incident for {incident_id}.",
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
