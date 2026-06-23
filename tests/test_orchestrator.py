from __future__ import annotations

import sys
from pathlib import Path

import pytest

from codetrials.db import RunRepository
from codetrials.git import WorktreeManager
from codetrials.orchestrator import RunOrchestrator
from codetrials.planner import build_plan
from codetrials.schemas import (
    AgentConfig,
    ExpectationsConfig,
    RepositoryConfig,
    SuiteConfig,
    TaskConfig,
    VerificationConfig,
)
from codetrials.trace import parse_trace
from tests.git_helpers import create_repository, git


def test_executes_agent_verifies_diff_and_cleans_worktree(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    script = root / "agent.py"
    script.write_text(
        "from pathlib import Path\nPath('tracked.txt').write_text('fixed\\n')\n",
        encoding="utf-8",
    )
    git(root, "add", ".")
    git(root, "commit", "-m", "add agent")
    suite_path = tmp_path / "suite.yaml"
    suite = SuiteConfig(
        version="0.1",
        name="integration",
        repo=RepositoryConfig(path=str(root)),
        agents=[
            AgentConfig(
                name="good",
                command_template=[sys.executable, "agent.py", "{task_file}"],
            )
        ],
        tasks=[
            TaskConfig(
                id="fix",
                title="Fix file",
                prompt="Fix tracked.txt",
                tags=["bugfix", "demo"],
                verify=[
                    VerificationConfig(
                        name="check",
                        command=[
                            sys.executable,
                            "-c",
                            "from pathlib import Path; "
                            "assert Path('tracked.txt').read_text() == 'fixed\\n'",
                        ],
                    )
                ],
            )
        ],
    )

    suite_result = RunOrchestrator().execute(
        build_plan(suite, suite_path=suite_path), suite_name=suite.name
    )

    assert len(suite_result.runs) == 1
    result = suite_result.runs[0]
    assert result.status == "passed"
    assert result.score.grade == "A"
    assert result.diff.files == ("tracked.txt",)
    assert result.worktree_path is None
    assert Path(result.artifact_directory, "diff.patch").exists()
    assert Path(result.artifact_directory, "report.json").exists()
    assert Path(result.artifact_directory, "report.html").exists()
    assert suite_result.suite_run_id in result.artifact_directory
    history = RunRepository(root)
    assert history.get_suite_run(suite_result.suite_run_id) is not None
    persisted = history.list_agent_runs(suite_result.suite_run_id)[0]
    assert persisted.run_id == result.run_id
    assert persisted.task_tags == ("bugfix", "demo")
    assert (root / "tracked.txt").read_text(encoding="utf-8") == "base\n"
    trace_path = Path(result.artifact_directory, "trace.jsonl")
    events = parse_trace(trace_path)
    assert events[0].type == "session_started"
    assert events[-1].type == "session_finished"
    event_types = {event.type for event in events}
    assert {
        "worktree_snapshot",
        "command_started",
        "command_finished",
        "diff_captured",
        "changed_file",
        "score_calculated",
    } <= event_types
    command = next(event for event in events if event.type == "command_finished")
    assert Path(result.artifact_directory, str(command.data["stdout_path"])).is_file()
    manifest = Path(result.artifact_directory, "manifest.json").read_text(encoding="utf-8")
    assert '"relative_path": "trace.jsonl"' in manifest


def test_isolates_repository_discovery_failure(tmp_path: Path) -> None:
    suite_path = tmp_path / "suite.yaml"
    suite = SuiteConfig(
        version="0.1",
        name="broken",
        repo=RepositoryConfig(path=str(tmp_path / "not-a-repo")),
        agents=[AgentConfig(name="fake", command_template=["fake", "{task_file}"])],
        tasks=[TaskConfig(id="task", title="Task", prompt="Fix")],
    )

    with pytest.raises(Exception, match="does not exist"):
        RunOrchestrator().execute(
            build_plan(suite, suite_path=suite_path), suite_name=suite.name
        )


def test_failed_worktree_creation_still_leaves_complete_trace(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = create_repository(tmp_path / "repo")
    suite_path = tmp_path / "suite.yaml"
    suite = SuiteConfig(
        version="0.1",
        name="worktree-failure",
        repo=RepositoryConfig(path=str(root)),
        agents=[AgentConfig(name="fake", command_template=["fake", "{task_file}"])],
        tasks=[TaskConfig(id="task", title="Task", prompt="Fix")],
    )

    def fail_create(_manager: WorktreeManager, _run_id: str, _base: str) -> Path:
        raise RuntimeError("synthetic worktree failure")

    monkeypatch.setattr(WorktreeManager, "create", fail_create)
    suite_result = RunOrchestrator().execute(
        build_plan(suite, suite_path=suite_path), suite_name=suite.name
    )

    result = suite_result.runs[0]
    events = parse_trace(Path(result.artifact_directory, "trace.jsonl"))
    assert result.status == "error"
    assert events[0].type == "session_started"
    assert events[-1].type == "session_finished"
    assert any(
        event.type == "error" and event.data["error_type"] == "RuntimeError"
        for event in events
    )
    assert all(event.type != "worktree_snapshot" for event in events)


def test_tracing_can_be_disabled(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    suite_path = tmp_path / "suite.yaml"
    suite = SuiteConfig(
        version="0.1",
        name="no-trace",
        repo=RepositoryConfig(path=str(root)),
        agents=[
            AgentConfig(
                name="noop",
                command_template=[sys.executable, "-c", "pass", "{task_file}"],
            )
        ],
        tasks=[
            TaskConfig(
                id="task",
                title="Task",
                prompt="Fix",
                expectations=ExpectationsConfig(require_diff=False),
            )
        ],
    )

    suite_result = RunOrchestrator().execute(
        build_plan(suite, suite_path=suite_path),
        suite_name=suite.name,
        trace=False,
    )

    assert not Path(suite_result.runs[0].artifact_directory, "trace.jsonl").exists()
