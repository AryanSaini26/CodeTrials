from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident.benchmark import (
    incident_benchmark_report_html,
    run_incident_benchmark,
)


def test_incident_benchmark_runs_all_scenarios() -> None:
    cases = run_incident_benchmark("all")
    names = {case.scenario for case in cases}

    assert len(cases) == 10
    assert {
        "ai-payment-regression",
        "ai-auth-regression",
        "missing-monitor-delayed-detection",
        "validation-gap-regression",
        "dependency-runtime-failure",
        "feature-flag-misconfiguration",
        "unrelated-incident-ai-change-unlikely",
        "insufficient-evidence",
        "successful-rollback-recovery",
        "failed-recovery-regression-persists",
    } == names
    assert all(case.matched for case in cases)


def test_incident_benchmark_report_is_honest_and_public_safe() -> None:
    html = incident_benchmark_report_html("all", run_incident_benchmark("all"))

    assert "local fixtures; demo data" in html
    assert "no raw logs, source, secrets, customer data" in html
    for forbidden in ("fixture://", "stack trace", "customer email", "AKIA"):
        assert forbidden not in html


def test_incident_benchmark_cli_list_run_report(tmp_path: Path) -> None:
    runner = CliRunner()
    list_result = runner.invoke(app, ["incident-benchmark", "list"])
    assert list_result.exit_code == 0
    assert "ai-release-incident-mvp" in list_result.output

    out_dir = tmp_path / "bench"
    run_result = runner.invoke(
        app,
        ["incident-benchmark", "run", "ai-release-incident-mvp", "--out", str(out_dir)],
    )
    assert run_result.exit_code == 0
    data = json.loads((out_dir / "results.json").read_text(encoding="utf-8"))
    assert len(data) == 10
    assert all(item["matched"] for item in data)

    report = tmp_path / "incident-benchmark.html"
    report_result = runner.invoke(
        app,
        ["incident-benchmark", "report", "latest", "--out", str(report)],
    )
    assert report_result.exit_code == 0
    assert "CodeTrials incident benchmark" in report.read_text(encoding="utf-8")
