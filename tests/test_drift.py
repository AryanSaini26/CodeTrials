from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.analysis import analyze_drift
from codetrials.cli import app
from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.results import RunStatus
from tests.git_helpers import create_repository
from tests.test_report import sample_result

runner = CliRunner()


def _suite_record(run_id: str, started_at: str, root: Path) -> SuiteRunRecord:
    return SuiteRunRecord(
        id=run_id,
        suite_name="Drift",
        suite_path="suite.yaml",
        repo_root=str(root),
        base_commit="abc",
        started_at=started_at,
        finished_at=started_at,
        status="passed",
        total_runs=0,
        passed_runs=0,
        failed_runs=0,
        blocked_runs=0,
        error_runs=0,
        average_score=0,
        artifact_directory=str(root),
        report_json_path=None,
        report_html_path=None,
    )


def _insert_run(
    history: RunRepository, suite_run_id: str, agent: str, status: RunStatus, score: float
) -> None:
    base = sample_result()
    result = replace(
        base,
        run_id=f"{suite_run_id}-{agent}",
        suite_run_id=suite_run_id,
        agent_name=agent,
        status=status,
        score=replace(base.score, final_score=score, risk_penalty=0),
    )
    history.insert_agent_run(suite_run_id, result)


def _two_runs(root: Path) -> RunRepository:
    history = RunRepository(root)
    history.insert_suite_run(_suite_record("suite-old", "2026-01-01T00:00:00Z", root))
    history.insert_suite_run(_suite_record("suite-new", "2026-02-01T00:00:00Z", root))
    # Previous run: one pass, one fail (50% pass, avg score 75).
    _insert_run(history, "suite-old", "a", "passed", 90)
    _insert_run(history, "suite-old", "b", "failed", 60)
    # Current run: both pass, higher scores -> improvement.
    _insert_run(history, "suite-new", "a", "passed", 95)
    _insert_run(history, "suite-new", "b", "passed", 85)
    return history


def test_drift_detects_improvement(tmp_path: Path) -> None:
    history = _two_runs(tmp_path)
    result = analyze_drift(history, "suite-new")
    assert result.previous_run_id == "suite-old"
    metrics = {item.name: item for item in result.metrics}
    assert metrics["pass_rate"].direction == "improved"
    assert metrics["avg_score"].direction == "improved"
    assert not result.regressions


def test_drift_detects_regression(tmp_path: Path) -> None:
    history = RunRepository(tmp_path)
    history.insert_suite_run(_suite_record("suite-old", "2026-01-01T00:00:00Z", tmp_path))
    history.insert_suite_run(_suite_record("suite-new", "2026-02-01T00:00:00Z", tmp_path))
    _insert_run(history, "suite-old", "a", "passed", 90)
    _insert_run(history, "suite-new", "a", "failed", 40)
    result = analyze_drift(history, "suite-new")
    assert "pass_rate" in result.regressions
    assert "avg_score" in result.regressions


def test_drift_no_previous_run(tmp_path: Path) -> None:
    history = RunRepository(tmp_path)
    history.insert_suite_run(_suite_record("suite-new", "2026-02-01T00:00:00Z", tmp_path))
    _insert_run(history, "suite-new", "a", "passed", 90)
    result = analyze_drift(history, "suite-new")
    assert not result.has_previous
    assert result.metrics == ()


def test_drift_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    _two_runs(root)
    monkeypatch.chdir(root)
    result = runner.invoke(app, ["drift", "suite-new"])
    assert result.exit_code == 0
    assert "Drift" in result.stdout
