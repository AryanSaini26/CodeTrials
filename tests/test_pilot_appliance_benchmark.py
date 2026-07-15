# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false
"""Batch 15: Assessment benchmark suite."""

from __future__ import annotations

from codetrials.pilot_appliance.benchmark_suite import (
    BENCHMARK_SCENARIOS,
    render_report,
    run_benchmark,
)
from codetrials.pilot_appliance.privacy import assert_pilot_public_artifact


def test_all_benchmark_scenarios_match() -> None:
    cases = run_benchmark("all")
    assert len(cases) == len(BENCHMARK_SCENARIOS)
    failing = [(c.scenario, c.expected, c.observed) for c in cases if not c.matched]
    assert failing == [], failing


def test_benchmark_deterministic() -> None:
    a = [c.to_dict() for c in run_benchmark("all")]
    b = [c.to_dict() for c in run_benchmark("all")]
    assert a == b


def test_single_scenario_and_unknown() -> None:
    cases = run_benchmark("private-data-rejected")
    assert len(cases) == 1 and cases[0].matched
    assert run_benchmark("nope") == []


def test_reports_source_free() -> None:
    cases = run_benchmark("all")
    html = render_report(cases, fmt="html")
    md = render_report(cases, fmt="markdown")
    assert "assessment benchmark" in html.lower()
    assert "matched" in md
    assert_pilot_public_artifact(html, source="assessment-benchmark.html")
    assert_pilot_public_artifact(md, source="assessment-benchmark.md")


def test_required_scenarios_present() -> None:
    for required in ("full-assessment-success", "proof-tamper-invalid",
                     "missing-required-connector-blocked", "private-data-rejected",
                     "fake-claim-rejected"):
        assert required in BENCHMARK_SCENARIOS
