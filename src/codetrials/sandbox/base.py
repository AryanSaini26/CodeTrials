"""Sandbox abstraction for executing agent attempt commands.

A sandbox decides *where* an attempt's setup, agent, and verification commands
run. The default `worktree` sandbox runs commands directly on the host inside a
detached Git worktree. The `docker` sandbox runs the same commands inside a
container with the worktree mounted, giving stronger process and environment
isolation.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from codetrials.runtime import CommandRunner
from codetrials.schemas import SandboxConfig


class Sandbox(Protocol):
    @property
    def kind(self) -> str: ...

    def command_runner(self, worktree: Path) -> CommandRunner:
        """Return a runner that executes commands for the given worktree."""
        ...


def create_sandbox(config: SandboxConfig, runner: CommandRunner) -> Sandbox:
    """Build the sandbox selected by configuration."""
    if config.type == "hardened-docker":
        from codetrials.sandbox.hardened_docker import HardenedDockerSandbox

        return HardenedDockerSandbox(config)
    if config.type == "docker":
        from codetrials.sandbox.docker import DockerSandbox

        return DockerSandbox(config)
    from codetrials.sandbox.worktree import WorktreeSandbox

    return WorktreeSandbox(runner)
