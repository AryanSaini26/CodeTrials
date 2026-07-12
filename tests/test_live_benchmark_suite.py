# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false
"""Batch 12: v3.4 live benchmark suite."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.change.common import find_forbidden_keys
from codetrials.cli import app
from codetrials.live.benchmark_suite import (
    BENCHMARK_SCENARIOS,
    benchmark_report_html,
    benchmark_run_payload,
    run_live_benchmark,
)
from codetrials.risk import scan_and_redact

runner = CliRunner()


def _assert_public_text(text: str) -> None:
    assert "synthetic private diff" not in text
    assert "synthetic-fixture-secret" not in text
    assert "fortune 500" not in text.lower()
    assert "guaranteed compliance" not in text.lower()
    assert not scan_and_redact(text, "live-benchmark-test").matches


def test_live_benchmark_all_scenarios_match_and_are_source_free() -> None:
    cases = run_live_benchmark("all")

    assert len(cases) == len(BENCHMARK_SCENARIOS)
    misses = [case.to_dict() for case in cases if not case.matched]
    assert all(case.matched for case in cases), misses
    payload = benchmark_run_payload(cases)
    assert find_forbidden_keys(payload) == []
    _assert_public_text(json.dumps(payload, sort_keys=True))

    report = benchmark_report_html(cases)
    assert "CodeTrials live benchmark suite" in report
    assert "14/14 scenarios matched" in report
    _assert_public_text(report)


@pytest.mark.parametrize("scenario", BENCHMARK_SCENARIOS)
def test_live_benchmark_individual_scenarios_are_deterministic(scenario: str) -> None:
    first = run_live_benchmark(scenario)
    second = run_live_benchmark(scenario)

    assert len(first) == 1
    assert first[0].matched
    assert first[0].observed == second[0].observed
    assert first[0].expected == second[0].expected


def test_live_benchmark_unknown_target() -> None:
    assert run_live_benchmark("nope") == []


def test_live_benchmark_cli_list_run_and_report(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    out_dir = tmp_path / ".codetrials/live-benchmarks/latest"
    report_path = tmp_path / "live-benchmark.html"

    listed = runner.invoke(app, ["live-benchmark", "list"])
    assert listed.exit_code == 0, listed.output
    assert "pull-request-clean-approved" in listed.output
    assert "ci-template-valid" in listed.output

    run = runner.invoke(app, ["live-benchmark", "run", "all", "--out", str(out_dir)])
    assert run.exit_code == 0, run.output
    result_path = out_dir / "live-benchmark-results.json"
    assert result_path.is_file()
    result_text = result_path.read_text(encoding="utf-8")
    assert "live_benchmark_passed" in result_text
    _assert_public_text(result_text)

    report = runner.invoke(
        app,
        ["live-benchmark", "report", "latest", "--out", str(report_path)],
    )
    assert report.exit_code == 0, report.output
    assert report_path.is_file()
    html = report_path.read_text(encoding="utf-8")
    assert "CodeTrials live benchmark suite" in html
    _assert_public_text(html)


def test_live_benchmark_cli_rejects_unknown_target() -> None:
    result = runner.invoke(app, ["live-benchmark", "run", "missing-scenario"])
    assert result.exit_code == 2
    assert "Unknown live benchmark scenario" in result.output
