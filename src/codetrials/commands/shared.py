from pathlib import Path

from rich.console import Console

from codetrials.db import RunRepository
from codetrials.git.repo import GitError, run_git
from codetrials.runtime import CommandRunner
from codetrials.sandbox import Sandbox, create_sandbox
from codetrials.schemas import SandboxConfig, SuiteConfig

console = Console()
error_console = Console(stderr=True)


def resolve_sandbox(suite: SuiteConfig, override: str | None) -> Sandbox:
    config: SandboxConfig = suite.sandbox
    if override is not None:
        if override not in ("worktree", "docker", "hardened-docker"):
            raise ValueError(
                f"unknown sandbox {override!r}; use worktree, docker, or hardened-docker"
            )
        config = config.model_copy(update={"type": override})
    if config.type in ("docker", "hardened-docker"):
        from codetrials.sandbox import docker_available

        if not docker_available():
            raise ValueError(
                f"{config.type} sandbox requested but Docker is not available; "
                "start Docker or use --sandbox worktree"
            )
    return create_sandbox(config, CommandRunner())


def history_repository() -> RunRepository:
    return RunRepository(_repo_root())


def _repo_root() -> Path:
    root_result = run_git(Path.cwd(), "rev-parse", "--show-toplevel")
    if root_result.returncode != 0:
        raise GitError("command must be run inside a Git repository")
    return Path(root_result.stdout.strip())


def record_usage(event_type: str, *, quantity: float = 1.0) -> None:
    """Record a usage event; never let metering failures break a command."""
    try:
        from codetrials.usage import UsageStore

        UsageStore(_repo_root()).record(event_type, quantity=quantity)
    except Exception:
        pass
