# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 34: WorkGraph benchmark suite runs deterministically and all scenarios match."""

from __future__ import annotations

from codetrials.workgraph.benchmark_suite import (
    BENCHMARK_SCENARIOS,
    benchmark_report_html,
    run_scenario,
    run_workgraph_benchmark,
)


def test_all_scenarios_match() -> None:
    cases = run_workgraph_benchmark("all")
    assert len(cases) == len(BENCHMARK_SCENARIOS)
    assert all(c.matched for c in cases), [c.scenario for c in cases if not c.matched]


def test_single_scenario_and_report() -> None:
    assert run_scenario("backend-feature-workflow").matched is True
    html = benchmark_report_html(run_workgraph_benchmark("all"))
    assert "synthetic" in html.lower() or "demo" in html.lower()
