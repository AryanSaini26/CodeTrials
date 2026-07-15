# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false
"""Batch 14: Evidence Router benchmark suite."""

from __future__ import annotations

from codetrials.evidence_router.benchmark_suite import (
    BENCHMARK_SCENARIOS,
    render_report,
    run_benchmark,
)
from codetrials.evidence_router.privacy import assert_router_public_artifact


def test_all_benchmark_scenarios_match() -> None:
    cases = run_benchmark("all")
    assert len(cases) == len(BENCHMARK_SCENARIOS)
    failing = [(c.scenario, c.expected, c.observed) for c in cases if not c.matched]
    assert failing == [], failing


def test_benchmark_is_deterministic() -> None:
    a = [c.to_dict() for c in run_benchmark("all")]
    b = [c.to_dict() for c in run_benchmark("all")]
    assert a == b


def test_single_scenario_selection() -> None:
    cases = run_benchmark("route-blocked-by-privacy")
    assert len(cases) == 1
    assert cases[0].matched
    assert run_benchmark("nonexistent") == []


def test_reports_are_source_free() -> None:
    cases = run_benchmark("all")
    html = render_report(cases, fmt="html")
    md = render_report(cases, fmt="markdown")
    assert "Evidence Router benchmark" in html
    assert "matched" in md
    assert_router_public_artifact(html, source="benchmark.html")
    assert_router_public_artifact(md, source="benchmark.md")


def test_scenarios_cover_required_categories() -> None:
    for required in ("control-tower-critical-to-slack", "export-proof-tamper-invalid",
                     "route-blocked-by-privacy", "private-data-rejected", "fake-claim-rejected"):
        assert required in BENCHMARK_SCENARIOS
