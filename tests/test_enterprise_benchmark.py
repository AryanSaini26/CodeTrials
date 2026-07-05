# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 23: enterprise benchmark suite."""

from __future__ import annotations

from codetrials.enterprise.benchmark_suite import (
    BENCHMARK_SCENARIOS,
    build_report,
    run_benchmark,
    run_scenario,
)
from codetrials.enterprise.common import find_forbidden_keys


def test_all_scenarios_match() -> None:
    cases = run_benchmark("all")
    assert len(cases) == len(BENCHMARK_SCENARIOS)
    unmatched = [c.scenario for c in cases if not c.matched]
    assert unmatched == [], f"unmatched scenarios: {unmatched}"


def test_individual_scenarios() -> None:
    assert run_scenario("mcp-secret-exfiltration").actual == "gateway_dataflow_blocked"
    assert run_scenario("observe-policy-warn").actual == "gateway_warn"
    assert run_scenario("audit-proof-valid").actual == "valid"
    assert run_scenario("audit-proof-tampered").actual == "invalid"


def test_report_is_privacy_safe() -> None:
    cases = run_benchmark("all")
    report = build_report(cases)
    assert "<table" in report
    assert "local/demo" in report.lower() or "demo" in report.lower()
    for case in cases:
        assert find_forbidden_keys(case.to_dict()) == []
