"""Default host-execution sandbox backed by a Git worktree."""

from __future__ import annotations

from pathlib import Path

from codetrials.runtime import CommandRunner


class WorktreeSandbox:
    """Run commands directly on the host inside the detached worktree.

    This isolates *code changes* (each attempt gets its own worktree) but does
    not isolate the process or environment. Use the Docker sandbox for stronger
    isolation when running untrusted agents.
    """

    kind = "worktree"

    def __init__(self, runner: CommandRunner | None = None) -> None:
        self._runner = runner or CommandRunner()

    def command_runner(self, worktree: Path) -> CommandRunner:
        return self._runner
