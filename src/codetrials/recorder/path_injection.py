"""Coordinate PATH-shim installation and flight-log parsing for one attempt."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from codetrials.recorder.command_log import RecordedCommand, parse_command_log
from codetrials.recorder.network import NetworkAttempt, network_attempts
from codetrials.recorder.shims import DEFAULT_RECORDED_COMMANDS, install_shims


@dataclass(slots=True)
class FlightRecorder:
    """Install command shims and read back what an attempt invoked.

    ``root`` is an attempt-local directory kept *outside* the Git worktree so the
    shims and log never appear in the captured diff.
    """

    root: Path
    commands: tuple[str, ...] = DEFAULT_RECORDED_COMMANDS
    installed: tuple[str, ...] = field(default_factory=tuple)

    @property
    def shim_dir(self) -> Path:
        return self.root / "bin"

    @property
    def log_path(self) -> Path:
        return self.root / "commands.log"

    def install(self) -> None:
        """Write the shim scripts and create an empty log."""
        self.installed = install_shims(self.shim_dir, self.commands)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.log_path.touch()

    def environment(self, base_path: str | None = None) -> dict[str, str]:
        """Return env overrides that activate recording for a CommandRunner."""
        real_path = base_path if base_path is not None else os.environ.get("PATH", "")
        return {
            "PATH": f"{self.shim_dir}{os.pathsep}{real_path}",
            "CODETRIALS_FLIGHT_LOG": str(self.log_path),
            "CODETRIALS_FLIGHT_REAL_PATH": real_path,
        }

    def records(self) -> tuple[RecordedCommand, ...]:
        return parse_command_log(self.log_path)

    def network(self) -> tuple[NetworkAttempt, ...]:
        return network_attempts(self.records())

    def discard_log(self) -> None:
        """Remove the raw log once structured artifacts have been written."""
        self.log_path.unlink(missing_ok=True)
