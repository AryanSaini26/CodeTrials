# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
"""v3.1 Public Launch Surface benchmark tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.market.benchmark_suite import (
    MARKET_BENCHMARK_ALIASES,
    MARKET_BENCHMARK_SCENARIOS,
    benchmark_payload,
    render_report,
    run_benchmark,
)

runner = CliRunner()


def test_market_benchmark_all_scenarios_match_and_are_deterministic() -> None:
    first = run_benchmark("all")
    second = run_benchmark("all")

    assert len(first) == len(MARKET_BENCHMARK_SCENARIOS)
    assert all(case.matched for case in first)
    assert all(case.score == 100 for case in first)
    assert [case.to_dict() for case in first] == [case.to_dict() for case in second]
    assert set(MARKET_BENCHMARK_SCENARIOS) == {
        "positioning-clear",
        "landing-page-valid",
        "demo-site-valid",
        "report-gallery-valid",
        "pipeline-add-move-summary",
        "sales-call-plan-appsec",
        "pilot-conversion-package",
        "fake-customer-rejected",
        "fake-revenue-rejected",
        "forbidden-data-rejected",
        "public-assets-valid",
    }


def test_market_benchmark_payload_and_report_are_source_free() -> None:
    cases = run_benchmark("all")
    payload = json.dumps(benchmark_payload("all", cases), sort_keys=True)
    html = render_report(cases)

    assert "positioning-clear" in html
    assert "forbidden-data-rejected" in html
    assert "no weaknesses detected" in payload
    for forbidden in (
        "buyer@example.invalid",
        "https://github.com/",
        "Customer approved",
        "guaranteed ROI",
        "raw logs",
        "raw prompts",
        "customer logos",
        "trusted by",
    ):
        assert forbidden.lower() not in payload.lower()
        assert forbidden.lower() not in html.lower()


def test_market_benchmark_individual_scenarios_explain_scores() -> None:
    for scenario in MARKET_BENCHMARK_SCENARIOS:
        cases = run_benchmark(scenario)

        assert len(cases) == 1
        case = cases[0]
        assert case.scenario == scenario
        assert case.expected
        assert case.observed
        assert 0 <= case.score <= 100
        assert case.to_dict()["weaknesses"]


def test_market_benchmark_cli_run_and_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)

    out_dir = tmp_path / ".codetrials" / "market-benchmarks" / "latest"
    run_result = runner.invoke(app, ["market-benchmark", "run", "all", "--out", str(out_dir)])
    report_result = runner.invoke(
        app,
        ["market-benchmark", "report", "latest", "--out", "market-benchmark.html"],
    )

    assert run_result.exit_code == 0, run_result.output
    assert report_result.exit_code == 0, report_result.output
    payload = json.loads((out_dir / "market-benchmark.json").read_text(encoding="utf-8"))
    assert payload["matched"] == payload["total"] == len(MARKET_BENCHMARK_SCENARIOS)
    assert payload["average_score"] == 100.0
    report = (tmp_path / "market-benchmark.html").read_text(encoding="utf-8")
    assert "CodeTrials Public Launch Surface benchmark" in report
    assert "pipeline-add-move-summary" in report


def test_market_benchmark_aliases_list_and_rejects_unknown_target() -> None:
    list_result = runner.invoke(app, ["market-benchmark", "list"])
    alias_result = runner.invoke(app, ["market-benchmark", "run", "validation-mvp"])
    run_result = runner.invoke(app, ["market-benchmark", "run", "nope"])

    assert "validation-mvp" in MARKET_BENCHMARK_ALIASES
    assert list_result.exit_code == 0
    assert "positioning-clear" in list_result.output
    assert "validation-mvp" in list_result.output
    assert alias_result.exit_code == 0, alias_result.output
    assert "4/4 scenarios matched" in alias_result.output
    assert run_result.exit_code == 2
    assert "Unknown market benchmark target" in run_result.output
