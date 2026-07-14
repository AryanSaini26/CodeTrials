# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 15: agentic exposure benchmark suite."""

from __future__ import annotations

from codetrials.exposure.benchmark_suite import (
    BENCHMARK_SCENARIOS,
    render_report,
    run_benchmark,
)
from codetrials.exposure.common import find_forbidden_keys


def test_all_scenarios_match() -> None:
    cases = run_benchmark("all")
    assert len(cases) == len(BENCHMARK_SCENARIOS)
    misses = [c.scenario for c in cases if not c.matched]
    assert misses == [], f"benchmark misses: {misses}"


def test_single_scenario() -> None:
    cases = run_benchmark("compromised-agent-high-blast-radius")
    assert len(cases) == 1
    assert cases[0].observed in ("high", "critical")


def test_unknown_target_empty() -> None:
    assert run_benchmark("nope") == []


def test_report_source_free() -> None:
    cases = run_benchmark("all")
    report = render_report(cases)
    assert "Source-free: True" in report
    assert f"{len(cases)}/{len(cases)} scenarios matched" in report
    assert find_forbidden_keys([c.to_dict() for c in cases]) == []


def test_tampered_proof_scenario() -> None:
    case = run_benchmark("tampered-proof-invalid")[0]
    assert case.matched is True
    assert case.observed == "invalid"


def test_private_data_scenario() -> None:
    case = run_benchmark("private-data-rejected")[0]
    assert case.matched is True
    assert case.observed == "EXPOSURE_PRIVACY_VIOLATION"
