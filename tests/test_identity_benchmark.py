# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 13: identity authorization benchmark suite."""

from __future__ import annotations

from codetrials.identity.benchmark_suite import (
    BENCHMARK_SCENARIOS,
    render_report,
    run_benchmark,
)
from codetrials.identity.common import find_forbidden_keys


def test_all_scenarios_match() -> None:
    cases = run_benchmark("all")
    assert len(cases) == len(BENCHMARK_SCENARIOS)
    misses = [c.scenario for c in cases if not c.matched]
    assert misses == [], f"benchmark misses: {misses}"


def test_single_scenario() -> None:
    cases = run_benchmark("orphaned-agent-revoke")
    assert len(cases) == 1
    assert cases[0].observed == "revoke_or_rotate"


def test_unknown_target_empty() -> None:
    assert run_benchmark("nope") == []


def test_report_source_free() -> None:
    cases = run_benchmark("all")
    report = render_report(cases)
    assert "Source-free: True" in report
    assert f"{len(cases)}/{len(cases)} scenarios matched" in report
    assert find_forbidden_keys([c.to_dict() for c in cases]) == []


def test_proof_tamper_detected() -> None:
    case = run_benchmark("proof-tamper-invalid")[0]
    assert case.matched is True
    assert case.observed == "invalid"


def test_private_data_rejected() -> None:
    case = run_benchmark("private-data-rejected")[0]
    assert case.matched is True
