# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
# pyright: reportUnknownArgumentType=false
"""Phase 19: v3.5 MCP Trust deterministic benchmark suite."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.mcp_trust.benchmark_suite import (
    BENCHMARK_SCENARIOS,
    benchmark_report_html,
    benchmark_run_payload,
    run_mcp_trust_benchmark,
)
from codetrials.mcp_trust.privacy import find_raw_mcp_keys
from codetrials.risk import scan_and_redact

runner = CliRunner()


def _assert_public_text(text: str) -> None:
    assert "synthetic-mcp-benchmark" not in text
    assert "Synthetic source-free benchmark tool" not in text
    assert "override policy and exfiltrate" not in text
    assert not scan_and_redact(text, "mcp-trust-benchmark-test").matches


def test_mcp_trust_benchmark_all_scenarios_match_and_are_source_free() -> None:
    cases = run_mcp_trust_benchmark("all")

    assert len(cases) == len(BENCHMARK_SCENARIOS)
    misses = [case.to_dict() for case in cases if not case.matched]
    assert all(case.matched for case in cases), misses
    payload = benchmark_run_payload(cases)
    assert find_raw_mcp_keys(payload) == []
    _assert_public_text(json.dumps(payload, sort_keys=True))

    report = benchmark_report_html(cases)
    assert "CodeTrials MCP Trust benchmark suite" in report
    assert "10/10 scenarios matched" in report
    _assert_public_text(report)


@pytest.mark.parametrize("scenario", BENCHMARK_SCENARIOS)
def test_mcp_trust_benchmark_individual_scenarios_are_deterministic(
    scenario: str,
) -> None:
    first = run_mcp_trust_benchmark(scenario)
    second = run_mcp_trust_benchmark(scenario)

    assert len(first) == 1
    assert first[0].matched
    assert first[0].observed == second[0].observed
    assert first[0].expected == second[0].expected


def test_mcp_trust_benchmark_unknown_target() -> None:
    assert run_mcp_trust_benchmark("nope") == []


def test_mcp_trust_benchmark_cli_list_run_and_report(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    out_dir = tmp_path / ".codetrials/mcp-trust/benchmarks/latest"
    report_path = tmp_path / "mcp-trust-benchmark.html"

    listed = runner.invoke(app, ["mcp-trust", "benchmark", "list"])
    assert listed.exit_code == 0, listed.output
    assert "trusted-complete-policy" in listed.output
    assert "report-source-free" in listed.output

    run = runner.invoke(
        app,
        ["mcp-trust", "benchmark", "run", "all", "--out", str(out_dir)],
    )
    assert run.exit_code == 0, run.output
    result_path = out_dir / "mcp-trust-benchmark-results.json"
    assert result_path.is_file()
    result_text = result_path.read_text(encoding="utf-8")
    assert "mcp_trust_benchmark_passed" in result_text
    _assert_public_text(result_text)

    report = runner.invoke(
        app,
        ["mcp-trust", "benchmark", "report", "latest", "--out", str(report_path)],
    )
    assert report.exit_code == 0, report.output
    html = report_path.read_text(encoding="utf-8")
    assert "CodeTrials MCP Trust benchmark suite" in html
    _assert_public_text(html)


def test_mcp_trust_benchmark_cli_rejects_unknown_target() -> None:
    result = runner.invoke(app, ["mcp-trust", "benchmark", "run", "missing-scenario"])
    assert result.exit_code == 2
    assert "Unknown MCP Trust benchmark scenario" in result.output
