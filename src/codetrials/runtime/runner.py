"""Timeout-aware, shell-free command execution with output redaction."""

from __future__ import annotations

import os
import selectors
import shlex
import signal
import subprocess
import tempfile
import time
from collections.abc import Iterable, Mapping
from contextlib import suppress
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path
from threading import Event

from codetrials.schemas.suite import Command

run_cancel: ContextVar[Event | None] = ContextVar("run_cancel", default=None)
_SAFE_ENV_NAMES = ("HOME", "LANG", "LC_ALL", "PATH", "TERM", "TMPDIR")
_OUTPUT_LIMIT = 1024 * 1024
_TRUNCATED = "[output truncated]"
_REDACTED = "[REDACTED]"


@dataclass(frozen=True, slots=True)
class CommandResult:
    argv: tuple[str, ...]
    exit_code: int
    duration_ms: int
    stdout: str
    stderr: str
    timed_out: bool = False
    cancelled: bool = False

    @property
    def succeeded(self) -> bool:
        return self.exit_code == 0 and not self.timed_out and not self.cancelled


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
        cancel: Event | None = None,
        pass_env: Iterable[str] = (),
    ) -> CommandResult:
        cancel = cancel or run_cancel.get()
        argv = normalize_command(command)
        environment, secret_values = _build_environment(pass_env, self._extra_env)
        started = time.monotonic()
        cancelled = False
        try:
            if cancel is not None and cancel.is_set():
                raise _Cancelled
            capture = _capture_posix if hasattr(os, "killpg") else _capture_files
            code, out, err, timed_out = capture(argv, cwd, environment, timeout_seconds, cancel)
        except _Cancelled:
            # Abandon partial output on cancellation, including potential secrets.
            code, out, err, timed_out, cancelled = 130, b"", b"", False, True
        except OSError as error:
            code, out, err, timed_out = 127, b"", str(error).encode(), False
        return CommandResult(
            argv=tuple(
                _redact(arg.replace("\r\n", "\n").replace("\r", "\n"), secret_values)
                for arg in argv
            ),
            exit_code=code,
            duration_ms=round((time.monotonic() - started) * 1000),
            stdout=_render(out, secret_values),
            stderr=_render(err, secret_values),
            timed_out=timed_out,
            cancelled=cancelled,
        )


class _Cancelled(Exception):
    pass


def _interval(deadline: float, cancel: Event | None) -> float:
    remaining = max(0.0, deadline - time.monotonic())
    if cancel is None:
        return remaining
    if cancel.is_set():
        raise _Cancelled
    return min(remaining, 0.05)


def _wait(process: subprocess.Popen[bytes], deadline: float, cancel: Event | None) -> int:
    while True:
        try:
            return process.wait(timeout=_interval(deadline, cancel))
        except subprocess.TimeoutExpired:
            if time.monotonic() >= deadline:
                raise


def _capture_posix(
    argv: tuple[str, ...], cwd: Path, env: dict[str, str], timeout: int, cancel: Event | None
) -> tuple[int, bytes, bytes, bool]:
    """Drain both pipes after the cap and keep one deadline for I/O and exit."""
    out, err = bytearray(), bytearray()
    deadline = time.monotonic() + timeout
    with (
        selectors.DefaultSelector() as selector,
        subprocess.Popen(
            argv,
            cwd=cwd,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
        ) as process,
    ):
        try:
            assert process.stdout is not None and process.stderr is not None
            output = {process.stdout.fileno(): out, process.stderr.fileno(): err}
            for fd in output:
                selector.register(fd, selectors.EVENT_READ)
            while selector.get_map():
                remaining = _interval(deadline, cancel)
                if remaining <= 0:
                    raise subprocess.TimeoutExpired(argv, timeout)
                for key, _ in selector.select(remaining):
                    part = os.read(key.fd, 65536)
                    if not part:
                        selector.unregister(key.fd)
                        continue
                    buf = output[key.fd]
                    # One extra byte distinguishes exact fits from truncation.
                    buf.extend(part[: _OUTPUT_LIMIT + 1 - len(buf)])
            code = _wait(process, deadline, cancel)
            timed_out = False
        except BaseException as error:
            # Kill before reaping the leader. Its group ID cannot yet be reused.
            with suppress(ProcessLookupError):
                os.killpg(process.pid, signal.SIGKILL)
            process.wait()
            if not isinstance(error, subprocess.TimeoutExpired):
                raise
            code, timed_out = 124, True
        return (
            code,
            bytes(out),
            bytes(err),
            timed_out,
        )


def _capture_files(
    argv: tuple[str, ...], cwd: Path, env: dict[str, str], timeout: int, cancel: Event | None
) -> tuple[int, bytes, bytes, bool]:
    """Windows selectors cannot monitor pipes. Spool locally and bound memory."""
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        deadline = time.monotonic() + timeout
        with subprocess.Popen(argv, cwd=cwd, env=env, stdout=out, stderr=err) as process:
            try:
                code = _wait(process, deadline, cancel)
                timed_out = False
            except BaseException as error:
                process.kill()
                process.wait()
                if not isinstance(error, subprocess.TimeoutExpired):
                    raise
                code, timed_out = 124, True
        out.seek(0)
        err.seek(0)
        return code, out.read(_OUTPUT_LIMIT + 1), err.read(_OUTPUT_LIMIT + 1), timed_out


def _render(raw: bytes, secret_values: tuple[str, ...]) -> str:
    if len(raw) > _OUTPUT_LIMIT:
        # Never retain a secret prefix split at the byte boundary.
        if secret_values:
            return _TRUNCATED
        return raw[:_OUTPUT_LIMIT].decode(errors="replace") + "\n" + _TRUNCATED
    text = raw.decode(errors="replace")
    return _redact(text.replace("\r\n", "\n").replace("\r", "\n"), secret_values)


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
            if value and (
                len(value) >= 6 or name.endswith(("_KEY", "TOKEN", "SECRET", "PASSWORD"))
            ):
                secret_values.append(value.replace("\r\n", "\n").replace("\r", "\n"))
    return environment, tuple(secret_values)


def _redact(text: str, secret_values: Iterable[str]) -> str:
    for value in sorted(secret_values, key=len, reverse=True):
        text = text.replace(value, _REDACTED)
    return text
