# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 13: change assurance benchmark suite + demo fixtures."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.change.benchmark_suite import (
    BENCHMARK_SCENARIOS,
    render_report,
    run_benchmark,
)
from codetrials.change.common import find_forbidden_keys
from codetrials.change.demo_fixture import DEMO_SCENARIOS, build_demo_fixture
from codetrials.cli import app

runner = CliRunner()


def test_all_benchmarks_match() -> None:
    cases = run_benchmark("all")
    assert len(cases) == len(BENCHMARK_SCENARIOS)
    assert all(case.matched for case in cases), [c.scenario for c in cases if not c.matched]
    report = render_report(cases)
    assert "Source-free: True" in report


def test_latest_benchmark_report_cli_alias(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    out = tmp_path / "change-benchmark.html"

    result = runner.invoke(app, ["change-benchmark", "report", "latest", "--out", str(out)])

    assert result.exit_code == 0, result.stdout
    assert out.is_file()
    assert "Change assurance benchmark" in out.read_text(encoding="utf-8")


def test_individual_benchmark() -> None:
    cases = run_benchmark("scanner-critical-blocked")
    assert len(cases) == 1
    assert cases[0].matched


def test_unknown_target() -> None:
    assert run_benchmark("nope") == []


def test_demo_fixtures_deterministic_and_source_free() -> None:
    for scenario in DEMO_SCENARIOS:
        a = build_demo_fixture(scenario)
        b = build_demo_fixture(scenario)
        assert a["recommendation"] == b["recommendation"]
        assert find_forbidden_keys(a["artifacts"]) == []


def test_proof_tamper_fixture_invalid() -> None:
    fixture = build_demo_fixture("proof-tamper")
    assert fixture["proof_valid"] is False


def test_clean_fixture_approved_and_signed() -> None:
    fixture = build_demo_fixture("clean-approved")
    assert fixture["recommendation"] == "approve_with_evidence"
    assert fixture["proof_valid"] is True
