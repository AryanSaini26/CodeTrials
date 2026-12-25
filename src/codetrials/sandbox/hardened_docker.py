"""Hardened Docker sandbox: stronger process and environment isolation.

Hardened mode applies defense-in-depth defaults on top of the standard Docker
sandbox: dropped capabilities, no-new-privileges, a read-only root filesystem
with writable tmpfs, a PID limit, and ``--network none``. It is stronger than the
plain docker sandbox, but Docker is not a perfect security boundary — still treat
untrusted code carefully.
"""

from __future__ import annotations

from pathlib import Path

from codetrials.runtime import CommandRunner
from codetrials.sandbox.docker import DockerCommandRunner
from codetrials.schemas import SandboxConfig

_DEFAULT_TMPFS = ("/tmp", "/var/tmp")
_DEFAULT_PIDS_LIMIT = 256


def harden_config(config: SandboxConfig) -> SandboxConfig:
    """Fill in strong defaults for any hardening fields the user left unset."""
    updates: dict[str, object] = {"type": "hardened-docker"}
    if config.network != "default":
        updates["network"] = "none"
    if not config.cap_drop:
        updates["cap_drop"] = ["ALL"]
    if not config.no_new_privileges:
        updates["no_new_privileges"] = True
    if not config.readonly_rootfs:
        updates["readonly_rootfs"] = True
    if not config.tmpfs:
        updates["tmpfs"] = list(_DEFAULT_TMPFS)
    if config.pids_limit is None:
        updates["pids_limit"] = _DEFAULT_PIDS_LIMIT
    if config.cpus is None:
        updates["cpus"] = 2.0
    if config.memory is None:
        updates["memory"] = "2g"
    return config.model_copy(update=updates)


class HardenedDockerSandbox:
    """Run attempt commands in a hardened container with the worktree mounted."""

    kind = "hardened-docker"

    def __init__(self, config: SandboxConfig) -> None:
        self.config = harden_config(config)

    def command_runner(self, worktree: Path) -> CommandRunner:
        return DockerCommandRunner(worktree, self.config)
