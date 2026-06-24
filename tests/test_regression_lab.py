from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.regression import compare_runs
from codetrials.results import RunStatus
from tests.test_report import sample_result


def _suite(history: RunRepository, suite_id: str) -> None:
    history.insert_suite_run(
        SuiteRunRecord(
            id=suite_id,
            suite_name="Bench",
            suite_path="suite.yaml",
            repo_root="/repo",
            base_commit="abc",
            started_at="start",
            finished_at="finish",
            status="passed",
            total_runs=0,
            passed_runs=0,
            failed_runs=0,
            blocked_runs=0,
            error_runs=0,
            average_score=0,
            artifact_directory="/repo/runs",
            report_json_path=None,
            report_html_path=None,
        )
    )


def _insert(
    history: RunRepository,
    suite_id: str,
    agent: str,
    task: str,
    status: RunStatus,
    score: float,
) -> None:
    base = sample_result()
    result = replace(
        base,
        run_id=f"{suite_id}-{agent}-{task}",
        suite_run_id=suite_id,
        agent_name=agent,
        task_id=task,
        status=status,
        score=replace(base.score, final_score=score),
    )
    history.insert_agent_run(suite_id, result)


def test_detects_regression_and_fix(tmp_path: Path) -> None:
    history = RunRepository(tmp_path)
    _suite(history, "base")
    _suite(history, "cand")
    # task-a: passed -> failed (regression); task-b: failed -> passed (fix);
    # task-c: stable pass.
    _insert(history, "base", "claude", "task-a", "passed", 90)
    _insert(history, "base", "claude", "task-b", "failed", 40)
    _insert(history, "base", "claude", "task-c", "passed", 80)
    _insert(history, "cand", "claude", "task-a", "failed", 30)
    _insert(history, "cand", "claude", "task-b", "passed", 85)
    _insert(history, "cand", "claude", "task-c", "passed", 82)

    report = compare_runs(history, "base", "cand")
    by_task = {case.task_id: case for case in report.cases}
    assert by_task["task-a"].transition == "regression"
    assert by_task["task-b"].transition == "fix"
    assert by_task["task-c"].transition == "stable-pass"
    assert report.has_regressions
    assert by_task["task-a"].score_delta == -60.0


def test_new_and_removed_cases(tmp_path: Path) -> None:
    history = RunRepository(tmp_path)
    _suite(history, "base")
    _suite(history, "cand")
    _insert(history, "base", "claude", "old", "passed", 90)
    _insert(history, "cand", "claude", "new", "passed", 90)
    report = compare_runs(history, "base", "cand")
    counts = report.counts()
    assert counts["new"] == 1
    assert counts["removed"] == 1
