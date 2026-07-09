# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 17: console benchmark suite."""

from __future__ import annotations

from codetrials.console.benchmark_suite import (
    BENCHMARK_SCENARIOS,
    render_report,
    run_benchmark,
)
from codetrials.console.common import find_forbidden_keys


def test_all_benchmarks_match() -> None:
    cases = run_benchmark("all")
    assert len(cases) == len(BENCHMARK_SCENARIOS)
    assert all(case.matched for case in cases), [c.scenario for c in cases if not c.matched]
    html = render_report(cases)
    assert "match" in html
    assert find_forbidden_keys([c.to_dict() for c in cases]) == []


def test_mvp_groups() -> None:
    for group in ("state-mvp", "sessions-mvp", "incidents-mvp", "trust-mvp", "evidence-mvp"):
        cases = run_benchmark(group)
        assert cases
        assert all(case.matched for case in cases)


def test_unknown_target() -> None:
    assert run_benchmark("nope") == []


def test_report_is_local_demo() -> None:
    assert "local demo" in render_report(run_benchmark("all")).lower()
