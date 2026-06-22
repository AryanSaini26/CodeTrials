from __future__ import annotations

import sys
from pathlib import Path

from codetrials.orchestrator import RunOrchestrator
from codetrials.planner import build_plan
from codetrials.schemas import (
    AgentConfig,
    RepositoryConfig,
    SuiteConfig,
    TaskConfig,
    VerificationConfig,
)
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

    results = RunOrchestrator().execute(
        build_plan(suite, suite_path=suite_path), suite_name=suite.name
    )

    assert len(results) == 1
    result = results[0]
    assert result.status == "passed"
    assert result.score.grade == "A"
    assert result.diff.files == ("tracked.txt",)
    assert result.worktree_path is None
    assert Path(result.artifact_directory, "diff.patch").exists()
    assert Path(result.artifact_directory, "report.json").exists()
    assert Path(result.artifact_directory, "report.html").exists()
    assert (root / "tracked.txt").read_text(encoding="utf-8") == "base\n"


def test_isolates_repository_discovery_failure(tmp_path: Path) -> None:
    suite_path = tmp_path / "suite.yaml"
    suite = SuiteConfig(
        version="0.1",
        name="broken",
        repo=RepositoryConfig(path=str(tmp_path / "not-a-repo")),
        agents=[AgentConfig(name="fake", command_template=["fake", "{task_file}"])],
        tasks=[TaskConfig(id="task", title="Task", prompt="Fix")],
    )

    result = RunOrchestrator().execute(
        build_plan(suite, suite_path=suite_path), suite_name=suite.name
    )[0]

    assert result.status == "error"
    assert "does not exist" in (result.error or "")
