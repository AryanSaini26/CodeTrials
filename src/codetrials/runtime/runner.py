"""Timeout-aware, shell-free command execution with output redaction."""

from __future__ import annotations

import os
import shlex
import subprocess
import time
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from codetrials.schemas.suite import Command

_SAFE_ENV_NAMES = ("HOME", "LANG", "LC_ALL", "PATH", "TERM", "TMPDIR")
_REDACTED = "[REDACTED]"


@dataclass(frozen=True, slots=True)
class CommandResult:
    argv: tuple[str, ...]
    exit_code: int
    duration_ms: int
    stdout: str
    stderr: str
    timed_out: bool = False

    @property
    def succeeded(self) -> bool:
        return self.exit_code == 0 and not self.timed_out


class CommandRunner:
    """Execute trusted configured commands without an implicit shell."""

    def __init__(self, *, extra_env: Mapping[str, str] | None = None) -> None:
        self._extra_env: dict[str, str] = dict(extra_env or {})

    def run(
        self,
        command: Command,
        *,
        cwd: Path,
        timeout_seconds: int,
        pass_env: Iterable[str] = (),
    ) -> CommandResult:
        argv = normalize_command(command)
        environment, secret_values = _build_environment(pass_env, self._extra_env)
        started = time.monotonic()
        try:
            completed = subprocess.run(
                argv,
                cwd=cwd,
                env=environment,
                check=False,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
            )
            duration_ms = round((time.monotonic() - started) * 1000)
            return CommandResult(
                argv=argv,
                exit_code=completed.returncode,
                duration_ms=duration_ms,
                stdout=_redact(completed.stdout, secret_values),
                stderr=_redact(completed.stderr, secret_values),
            )
        except subprocess.TimeoutExpired as error:
            duration_ms = round((time.monotonic() - started) * 1000)
            return CommandResult(
                argv=argv,
                exit_code=124,
                duration_ms=duration_ms,
                stdout=_redact(_as_text(error.stdout), secret_values),
                stderr=_redact(_as_text(error.stderr), secret_values),
                timed_out=True,
            )
        except OSError as error:
            duration_ms = round((time.monotonic() - started) * 1000)
            return CommandResult(
                argv=argv,
                exit_code=127,
                duration_ms=duration_ms,
                stdout="",
                stderr=str(error),
            )


def normalize_command(command: Command) -> tuple[str, ...]:
    """Convert a configured command to an argument vector."""
    arguments = shlex.split(command) if isinstance(command, str) else command
    if not arguments or any(not argument for argument in arguments):
        raise ValueError("command must contain non-empty arguments")
    return tuple(arguments)


def _build_environment(
    pass_env: Iterable[str], extra_env: Mapping[str, str]
) -> tuple[dict[str, str], tuple[str, ...]]:
    environment = {name: os.environ[name] for name in _SAFE_ENV_NAMES if name in os.environ}
    environment.update(extra_env)
    secret_values: list[str] = []
    for name in pass_env:
        value = os.environ.get(name)
        if value is not None:
            environment[name] = value
            if value:
                secret_values.append(value)
    return environment, tuple(secret_values)


def _redact(text: str, secret_values: Iterable[str]) -> str:
    for value in secret_values:
        text = text.replace(value, _REDACTED)
    return text


def _as_text(value: str | bytes | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode(errors="replace")
    return value
