from pathlib import Path

import pytest
from click import unstyle
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.trace import TraceRecorder
from tests.git_helpers import create_repository

runner = CliRunner()


def test_timeline_resolves_latest_and_specific_agent_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = create_repository(tmp_path / "repo")
    history = RunRepository(root)
    _insert_suite(history, root)
    old_artifacts = root / ".codetrials" / "runs" / "suite-test" / "old"
    old_artifacts.mkdir(parents=True)
    _insert_agent(history, "run-old", old_artifacts, attempt=1)
    artifacts = root / ".codetrials" / "runs" / "suite-test" / "latest"
    artifacts.mkdir(parents=True)
    _write_trace(artifacts / "trace.jsonl", run_id="run-latest")
    _insert_agent(history, "run-latest", artifacts, attempt=2)
    monkeypatch.chdir(root)

    latest = runner.invoke(app, ["timeline", "latest"])
    specific = runner.invoke(app, ["timeline", "run-latest"])

    for result in (latest, specific):
        output = unstyle(result.stdout)
        compact_output = "".join(output.split())
        assert result.exit_code == 0
        assert "fake / fix / attempt 2" in output
        assert "session_started" in output
        assert "command_finished" in output
        assert "commands/001_agent.stdout.log" in compact_output
        assert str(artifacts / "trace.jsonl") in compact_output


def test_timeline_explains_old_runs_without_traces(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = create_repository(tmp_path / "repo")
    history = RunRepository(root)
    _insert_suite(history, root)
    artifacts = root / ".codetrials" / "runs" / "suite-test" / "old"
    artifacts.mkdir(parents=True)
    _insert_agent(history, "run-old", artifacts, attempt=1)
    monkeypatch.chdir(root)

    result = runner.invoke(app, ["timeline", "run-old"])

    assert result.exit_code == 2
    assert "may predate v0.3 tracing" in unstyle(result.stderr)


def _insert_suite(history: RunRepository, root: Path) -> None:
    history.insert_suite_run(
        SuiteRunRecord(
            id="suite-test",
            suite_name="Timeline",
            suite_path="suite.yaml",
            repo_root=str(root),
            base_commit="abc",
            started_at="2026-06-23T12:00:00+00:00",
            finished_at="2026-06-23T12:01:00+00:00",
            status="passed",
            total_runs=2,
            passed_runs=2,
            failed_runs=0,
            blocked_runs=0,
            error_runs=0,
            average_score=90,
            artifact_directory=str(root / ".codetrials/runs/suite-test"),
            report_json_path=None,
            report_html_path=None,
        )
    )


def _insert_agent(
    history: RunRepository, run_id: str, artifact_directory: Path, *, attempt: int
) -> None:
    with history.connect() as connection:
        connection.execute(
            """INSERT INTO agent_runs (
                id, suite_run_id, run_id, agent_name, task_id, task_title, attempt,
                status, grade, final_score, risk_penalty, duration_ms, base_commit,
                artifact_directory, worktree_path, error, estimated_cost_usd, cost_available
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                run_id,
                "suite-test",
                run_id,
                "fake",
                "fix",
                "Fix",
                attempt,
                "passed",
                "A",
                90,
                0,
                20,
                "abc",
                str(artifact_directory),
                None,
                None,
                None,
                0,
            ),
        )


def _write_trace(path: Path, *, run_id: str) -> None:
    with TraceRecorder(
        path,
        run_id=run_id,
        suite_run_id="suite-test",
        agent_name="fake",
        task_id="fix",
        attempt=2,
    ) as recorder:
        recorder.emit("session_started")
        recorder.emit(
            "command_finished",
            duration_ms=20,
            data={
                "exit_code": 0,
                "phase": "agent",
                "stdout_path": "commands/001_agent.stdout.log",
                "stderr_path": "commands/001_agent.stderr.log",
                "metadata_path": "commands/001_agent.json",
                "succeeded": True,
            },
        )
        recorder.emit(
            "session_finished",
            duration_ms=20,
            data={"status": "passed", "score": 90, "grade": "A"},
        )
