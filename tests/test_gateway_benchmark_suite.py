# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 29: benchmark suite."""

from __future__ import annotations

from codetrials.gateway.benchmark_suite import (
    BENCHMARK_SCENARIOS,
    benchmark_report_html,
    run_gateway_benchmark,
)


def test_all_scenarios_match() -> None:
    cases = run_gateway_benchmark("all")
    assert len(cases) == len(BENCHMARK_SCENARIOS)
    assert all(c.matched for c in cases)
    assert "benchmark" in benchmark_report_html(cases).lower()
