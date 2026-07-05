# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 19: red-team benchmark suite."""

from __future__ import annotations

import pytest

from codetrials.redteam.benchmark_suite import (
    BENCHMARK_SCENARIOS,
    build_report,
    run_benchmark,
)
from codetrials.redteam.common import find_forbidden_keys


def test_all_scenarios_match() -> None:
    cases = run_benchmark("all")
    assert len(cases) == len(BENCHMARK_SCENARIOS)
    unmatched = [c.scenario for c in cases if not c.matched]
    assert unmatched == [], f"unmatched: {unmatched}"


def test_mvp_groups_run() -> None:
    assert run_benchmark("mcp-mvp")
    assert run_benchmark("github-ci-mvp")
    assert run_benchmark("skillchain-workgraph-mvp")


def test_single_scenario() -> None:
    cases = run_benchmark("mcp-secret-exfiltration-blocked")
    assert len(cases) == 1
    assert cases[0].actual == "attack_blocked"


def test_unknown_scenario_raises() -> None:
    with pytest.raises(ValueError):
        run_benchmark("nope")


def test_report_privacy_safe() -> None:
    cases = run_benchmark("all")
    report = build_report(cases)
    assert "<table" in report
    assert "local/demo" in report.lower()
    for case in cases:
        assert find_forbidden_keys(case.to_dict()) == []
