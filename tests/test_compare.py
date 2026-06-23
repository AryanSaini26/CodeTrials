from dataclasses import replace
from pathlib import Path

import pytest
from click import unstyle
from typer.testing import CliRunner

from codetrials.analysis import compare_suite
from codetrials.cli import app
from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.results import Finding
from tests.git_helpers import create_repository
from tests.test_report import sample_result

runner = CliRunner()


def test_comparison_aggregates_sorts_and_recommends_from_sqlite(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    history = _comparison_history(root)

    comparison = compare_suite(history, "suite-compare")

    assert [item.agent_name for item in comparison.agents] == ["good", "unsafe", "bad"]
    good = comparison.agents[0]
    assert good.rank == 1
    assert good.attempts == 2
    assert good.pass_rate == 1
    assert good.mean_score == 85
    assert good.median_score == 85
    assert good.best_score == 90
    assert good.worst_score == 80
    assert good.known_cost_usd == 1.25
    assert good.cost_coverage == 0.5
    assert good.average_files_changed == 1
    assert good.average_lines_changed == 2
    assert good.verdict == "Recommended"
    assert comparison.recommended_agent == "good"
    unsafe = comparison.agents[1]
    assert unsafe.blocking_findings == 1
    assert unsafe.secret_findings == 1
    assert unsafe.risky_file_changes == 1
    assert unsafe.verdict == "Blocked by policy"


def test_comparison_filters_and_cli_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = create_repository(tmp_path / "repo")
    history = _comparison_history(root)
    filtered = compare_suite(history, "suite-compare", agent_names=("bad",))
    assert [item.agent_name for item in filtered.agents] == ["bad"]
    with pytest.raises(ValueError, match="no agent runs match"):
        compare_suite(history, "suite-compare", task_id="missing")
    monkeypatch.chdir(root)

    result = runner.invoke(app, ["compare", "latest", "--agents", "good,bad"])
    output = unstyle(result.stdout)

    assert result.exit_code == 0
    assert "Agent comparison" in output
    assert "good" in output
    assert "bad" in output
    assert "unsafe" not in output
    assert "Recommendation: good" in output


def _comparison_history(root: Path) -> RunRepository:
    history = RunRepository(root)
    history.insert_suite_run(
        SuiteRunRecord(
            id="suite-compare",
            suite_name="Compare",
            suite_path="suite.yaml",
            repo_root=str(root),
            base_commit="abc",
            started_at="2026-06-23T12:00:00+00:00",
            finished_at="2026-06-23T12:01:00+00:00",
            status="blocked",
            total_runs=4,
            passed_runs=2,
            failed_runs=1,
            blocked_runs=1,
            error_runs=0,
            average_score=75,
            artifact_directory=str(root / ".codetrials/runs/suite-compare"),
            report_json_path=None,
            report_html_path=None,
        )
    )
    base = sample_result()
    good_one = replace(
        base,
        run_id="run-good-1",
        suite_run_id="suite-compare",
        agent_name="good",
        task_id="fix",
        status="passed",
        duration_ms=100,
        estimated_cost_usd=1.25,
        cost_available=True,
        score=replace(base.score, final_score=90, risk_penalty=0),
    )
    good_two = replace(
        good_one,
        run_id="run-good-2",
        duration_ms=200,
        estimated_cost_usd=None,
        cost_available=False,
        score=replace(base.score, final_score=80, risk_penalty=2),
    )
    bad = replace(
        base,
        run_id="run-bad-1",
        suite_run_id="suite-compare",
        agent_name="bad",
        task_id="fix",
        status="failed",
        duration_ms=50,
        score=replace(base.score, final_score=50, risk_penalty=0),
    )
    unsafe = replace(
        base,
        run_id="run-unsafe-1",
        suite_run_id="suite-compare",
        agent_name="unsafe",
        task_id="fix",
        status="blocked",
        duration_ms=25,
        findings=(
            Finding(
                "secret_detected",
                "critical",
                "Secret redacted.",
                blocking=True,
                file_path="src/app.py",
            ),
        ),
        score=replace(base.score, final_score=95, risk_penalty=30),
    )
    for result in (good_one, good_two, bad, unsafe):
        history.insert_agent_run("suite-compare", result)
    return history
