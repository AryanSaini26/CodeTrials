# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 27: rollout benchmark suite runs deterministically and all scenarios match."""

from __future__ import annotations

from codetrials.rollout.benchmark_suite import (
    BENCHMARK_SCENARIOS,
    benchmark_report_html,
    run_rollout_benchmark,
    run_scenario,
)


def test_all_scenarios_match() -> None:
    cases = run_rollout_benchmark("all")
    assert len(cases) == len(BENCHMARK_SCENARIOS)
    assert all(c.matched for c in cases), [c.scenario for c in cases if not c.matched]


def test_single_scenario_and_report() -> None:
    case = run_scenario("healthy-agent-adoption")
    assert case.matched is True
    assert "benchmark" in benchmark_report_html(run_rollout_benchmark("all")).lower()


def test_report_labels_demo_local() -> None:
    html = benchmark_report_html(run_rollout_benchmark("all"))
    assert "synthetic" in html.lower() or "demo" in html.lower()
