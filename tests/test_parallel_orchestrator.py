from __future__ import annotations

import sys
import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event
from unittest.mock import patch

import pytest

from codetrials.db import RunRepository
from codetrials.git.diff import DiffResult
from codetrials.orchestrator import RunOrchestrator
from codetrials.orchestrator_parallel import RunTask, execute_runs
from codetrials.planner import build_plan
from codetrials.results import RunResult, ScoreBreakdown
from codetrials.runtime.runner import CommandRunner
from codetrials.schemas import (
    AgentConfig,
    ExpectationsConfig,
    RepositoryConfig,
    SuiteConfig,
    TaskConfig,
)
from tests.git_helpers import create_repository, git


def _make_result(run_id: str) -> RunResult:
    return RunResult(
        run_id=run_id,
        suite_name="s",
        agent_name="a",
        task_id="t",
        task_title="t",
        status="passed",
        base_commit="x",
        duration_ms=1,
        setup_commands=(),
        agent_command=None,
        verifications=(),
        diff=DiffResult(patch="", files=(), lines_added=0, lines_deleted=0, binary_files=0),
        findings=(),
        score=ScoreBreakdown(0, 0, 0, 0, 0, 0, 0, "A"),
        artifact_directory="",
    )


def test_execute_runs_preserves_order() -> None:
    def make_task(index: int):
        def task() -> RunResult:
            # Later tasks finish first to prove ordering is by input, not completion.
            time.sleep(0.02 * (3 - index))
            return _make_result(f"run-{index}")

        return task

    results = execute_runs([make_task(i) for i in range(4)], max_workers=4)
    assert [result.run_id for result in results] == [f"run-{i}" for i in range(4)]


def test_execute_runs_sequential_when_single_worker() -> None:
    results = execute_runs([lambda: _make_result("only")], max_workers=1)
    assert [result.run_id for result in results] == ["only"]


def test_parallel_failure_cancels_siblings_and_skips_late_tasks(tmp_path: Path) -> None:
    started, cancelled, late = Event(), Event(), Event()

    def sibling() -> RunResult:
        started.set()
        result = CommandRunner().run(
            [sys.executable, "-c", "import time; time.sleep(10)"], cwd=tmp_path, timeout_seconds=5
        )
        if result.cancelled:
            cancelled.set()
        return _make_result("sibling")

    def fail() -> RunResult:
        assert started.wait(5)
        raise RuntimeError("worker failed")

    def queued() -> RunResult:
        late.set()
        return _make_result("late")

    pool = ThreadPoolExecutor(max_workers=2)

    class StaggeredTasks(list[RunTask]):
        def __iter__(self) -> Iterator[RunTask]:
            yield self[0]
            yield self[1]
            assert cancelled.wait(5)
            yield self[2]
            # Drain the queue before the caller can cancel pending futures.
            pool.shutdown()

    with (
        patch("codetrials.orchestrator_parallel.ThreadPoolExecutor", return_value=pool),
        pytest.raises(RuntimeError, match="worker failed"),
    ):
        execute_runs(StaggeredTasks([sibling, fail, queued]), max_workers=2)
    assert cancelled.is_set() and not late.is_set()


def _build_suite(root: Path) -> SuiteConfig:
    return SuiteConfig(
        version="0.1",
        name="parallel",
        repo=RepositoryConfig(path=str(root)),
        agents=[
            AgentConfig(name="a1", command_template=[sys.executable, "-c", "pass", "{task_file}"]),
            AgentConfig(name="a2", command_template=[sys.executable, "-c", "pass", "{task_file}"]),
        ],
        tasks=[
            TaskConfig(
                id="t1",
                title="T1",
                prompt="noop",
                expectations=ExpectationsConfig(require_diff=False),
            ),
            TaskConfig(
                id="t2",
                title="T2",
                prompt="noop",
                expectations=ExpectationsConfig(require_diff=False),
            ),
        ],
    )


def test_parallel_matches_sequential_logical_results(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    git(root, "add", ".")
    suite = _build_suite(root)
    suite_path = tmp_path / "suite.yaml"
    plan = build_plan(suite, suite_path=suite_path)

    parallel_result = RunOrchestrator().execute(
        plan, suite_name=suite.name, parallel=4
    )

    # Same number of runs and a unique artifact directory per attempt.
    assert len(parallel_result.runs) == 4
    directories = {run.artifact_directory for run in parallel_result.runs}
    assert len(directories) == 4
    # Report ordering is deterministic (agent-major, task-minor).
    identities = [(run.agent_name, run.task_id) for run in parallel_result.runs]
    assert identities == [("a1", "t1"), ("a1", "t2"), ("a2", "t1"), ("a2", "t2")]
    # Every run persisted exactly once without SQLite corruption.
    history = RunRepository(root)
    persisted = history.list_agent_runs(parallel_result.suite_run_id)
    assert len(persisted) == 4
    assert len({run.run_id for run in persisted}) == 4
