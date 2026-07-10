# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
"""v3.0 Launch Kit benchmark tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.launch.benchmark_suite import BENCHMARK_SCENARIOS, render_report, run_benchmark

runner = CliRunner()


def test_launch_benchmark_all_scenarios_match() -> None:
    cases = run_benchmark("all")

    assert len(cases) == len(BENCHMARK_SCENARIOS)
    assert all(case.matched for case in cases)
    assert {case.label for case in cases} == {"local_demo"}


def test_launch_benchmark_groups_and_report_are_source_free() -> None:
    cases = run_benchmark("intake-mvp")
    html = render_report(cases)

    assert len(cases) == 3
    assert "qualified-appsec-lead" in html
    assert "local_demo" in html
    for forbidden in (
        "buyer@example.invalid",
        "https://",
        "Customer approved",
        "guaranteed ROI",
        "raw logs",
        "raw prompts",
    ):
        assert forbidden not in html


def test_launch_benchmark_cli_run_and_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)

    out_dir = tmp_path / ".codetrials" / "launch-benchmarks" / "latest"
    run_result = runner.invoke(app, ["launch-benchmark", "run", "all", "--out", str(out_dir)])
    report_result = runner.invoke(
        app,
        ["launch-benchmark", "report", "latest", "--out", "launch-benchmark.html"],
    )

    assert run_result.exit_code == 0, run_result.output
    assert report_result.exit_code == 0, report_result.output
    payload = json.loads((out_dir / "launch-benchmark.json").read_text(encoding="utf-8"))
    assert payload["matched"] == payload["total"] == len(BENCHMARK_SCENARIOS)
    assert payload["label"] == "local_demo"
    report = (tmp_path / "launch-benchmark.html").read_text(encoding="utf-8")
    assert "CodeTrials Launch Kit benchmark" in report
    assert "case-study-fake-customer-rejected" in report


def test_launch_benchmark_cli_rejects_unknown_target() -> None:
    result = runner.invoke(app, ["launch-benchmark", "run", "nope"])

    assert result.exit_code == 2
    assert "Unknown launch benchmark target" in result.output
