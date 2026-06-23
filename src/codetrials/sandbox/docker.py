"""Docker-backed sandbox for stronger process and environment isolation.

Docker mode provides stronger process and environment isolation than local
worktree mode, but it is not a perfect security boundary. Users should still
treat untrusted code carefully.
"""

from __future__ import annotations

import contextlib
import os
import subprocess
import uuid
from collections.abc import Iterable
from pathlib import Path

from codetrials.runtime import CommandResult, CommandRunner, normalize_command
from codetrials.schemas import SandboxConfig
from codetrials.schemas.suite import Command

_SAFE_ENV_NAMES = ("HOME", "LANG", "LC_ALL", "PATH", "TERM", "TMPDIR")


def docker_available() -> bool:
    """Return True if a working Docker daemon is reachable."""
    try:
        completed = subprocess.run(
            ["docker", "info"],
            check=False,
            capture_output=True,
            text=True,
            timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return completed.returncode == 0


class DockerSandbox:
    """Run attempt commands inside a container with the worktree mounted."""

    kind = "docker"

    def __init__(self, config: SandboxConfig) -> None:
        self.config = config

    def command_runner(self, worktree: Path) -> CommandRunner:
        return DockerCommandRunner(worktree, self.config)


class DockerCommandRunner(CommandRunner):
    """Wrap each command in ``docker run`` against a mounted worktree."""

    def __init__(self, mount: Path, config: SandboxConfig) -> None:
        self.mount = mount.resolve()
        self.config = config

    def run(
        self,
        command: Command,
        *,
        cwd: Path,
        timeout_seconds: int,
        pass_env: Iterable[str] = (),
    ) -> CommandResult:
        argv = normalize_command(command)
        forwarded = self.forwarded_env_names(pass_env)
        container = f"codetrials-{uuid.uuid4().hex[:12]}"
        docker_argv = self.docker_argv(container, forwarded, argv)
        result = super().run(
            docker_argv,
            cwd=self.mount,
            timeout_seconds=timeout_seconds,
            pass_env=forwarded,
        )
        if result.timed_out:
            self._force_remove(container)
        return result

    def docker_argv(
        self, container: str, forwarded: tuple[str, ...], argv: tuple[str, ...]
    ) -> list[str]:
        """Build the ``docker run`` argument vector for one command."""
        docker_argv = [
            "docker",
            "run",
            "--rm",
            "--name",
            container,
            "-v",
            f"{self.mount}:/work",
            "-w",
            "/work",
        ]
        if self.config.network == "none":
            docker_argv += ["--network", "none"]
        if self.config.memory:
            docker_argv += ["--memory", self.config.memory]
        if self.config.cpus:
            docker_argv += ["--cpus", str(self.config.cpus)]
        for name in forwarded:
            docker_argv += ["-e", name]
        docker_argv.append(self.config.image)
        docker_argv += list(argv)
        return docker_argv

    def forwarded_env_names(self, pass_env: Iterable[str]) -> tuple[str, ...]:
        """Return env var names to forward into the container (host-present only)."""
        names: list[str] = []
        for name in (*self.config.pass_env, *pass_env):
            if name in _SAFE_ENV_NAMES:
                continue
            if name in os.environ and name not in names:
                names.append(name)
        return tuple(names)

    @staticmethod
    def _force_remove(container: str) -> None:
        with contextlib.suppress(OSError, subprocess.SubprocessError):
            subprocess.run(
                ["docker", "rm", "-f", container],
                check=False,
                capture_output=True,
                text=True,
                timeout=30,
            )
