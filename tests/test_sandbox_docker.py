from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.runtime import CommandRunner
from codetrials.sandbox import (
    DockerCommandRunner,
    DockerSandbox,
    WorktreeSandbox,
    create_sandbox,
    docker_available,
)
from codetrials.schemas import SandboxConfig


def test_create_sandbox_defaults_to_worktree() -> None:
    sandbox = create_sandbox(SandboxConfig(), CommandRunner())
    assert isinstance(sandbox, WorktreeSandbox)
    assert sandbox.kind == "worktree"


def test_create_sandbox_selects_docker() -> None:
    sandbox = create_sandbox(SandboxConfig(type="docker"), CommandRunner())
    assert isinstance(sandbox, DockerSandbox)
    assert sandbox.kind == "docker"


def test_worktree_sandbox_reuses_runner(tmp_path: Path) -> None:
    runner = CommandRunner()
    sandbox = WorktreeSandbox(runner)
    assert sandbox.command_runner(tmp_path) is runner


def test_docker_argv_isolates_network_and_env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CODEX_API_KEY", "shhh")
    config = SandboxConfig(
        type="docker",
        image="python:3.12-slim",
        network="none",
        memory="2g",
        cpus=2,
        pass_env=["CODEX_API_KEY"],
    )
    runner = DockerCommandRunner(tmp_path, config)
    forwarded = runner.forwarded_env_names(())
    argv = runner.docker_argv("codetrials-test", forwarded, ("pytest", "-q"))

    assert argv[:3] == ["docker", "run", "--rm"]
    assert "--network" in argv and "none" in argv
    assert "--memory" in argv and "2g" in argv
    assert "--cpus" in argv and "2.0" in argv
    assert "-e" in argv and "CODEX_API_KEY" in argv
    assert argv[-3:] == ["python:3.12-slim", "pytest", "-q"]
    # The mount point is the worktree, working dir is /work inside the container.
    assert f"{tmp_path.resolve()}:/work" in argv


def test_docker_does_not_forward_safe_env(tmp_path: Path) -> None:
    config = SandboxConfig(type="docker", pass_env=["PATH", "HOME"])
    runner = DockerCommandRunner(tmp_path, config)
    assert runner.forwarded_env_names(()) == ()


@pytest.mark.skipif(not docker_available(), reason="Docker is not available")
def test_docker_runs_command(tmp_path: Path) -> None:
    config = SandboxConfig(type="docker", image="python:3.12-slim", network="none")
    runner = DockerCommandRunner(tmp_path, config)
    result = runner.run(
        ["python", "-c", "print('hello-from-container')"],
        cwd=tmp_path,
        timeout_seconds=120,
    )
    assert result.exit_code == 0
    assert "hello-from-container" in result.stdout
