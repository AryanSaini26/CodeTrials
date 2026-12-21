"""Regression checks for noisy, incomplete and unsuccessful verification commands."""

import os
import sys
import time
from pathlib import Path

import pytest

from codetrials.runtime import CommandResult, CommandRunner
from codetrials.verify import VerificationResult


def negative(result: CommandResult) -> bool:
    return VerificationResult("before", True, 1.0, result, expected="fail").meets_expectation


@pytest.mark.parametrize("code", [-9, 0, 1, 2, 3, 4, 5, 124, 125, 126, 127, 137])
def test_only_test_failure_counts(code: int) -> None:
    result = CommandResult(("pytest",), code, 10, "", "", timed_out=code == 124)
    assert negative(result) == (code == 1)


def test_missing_executable_is_not_a_valid_baseline(tmp_path: Path) -> None:
    result = CommandRunner().run([str(tmp_path / "absent")], cwd=tmp_path, timeout_seconds=2)
    assert result.exit_code == 127
    assert not negative(result)


def test_noisy_dual_streams_are_drained_and_bounded(tmp_path: Path) -> None:
    script = """
import os
for _ in range(128):
    os.write(1, b'a' * 65536)
    os.write(2, b'b' * 65536)
"""
    result = CommandRunner().run([sys.executable, "-c", script], cwd=tmp_path, timeout_seconds=10)
    assert result.succeeded
    for content, char in [(result.stdout, "a"), (result.stderr, "b")]:
        assert content.startswith(char * 1024)
        assert len(content) < 1_049_000
        assert "[output truncated]" in content


def test_invalid_bytes_do_not_change_exit_status(tmp_path: Path) -> None:
    result = CommandRunner().run(
        [sys.executable, "-c", "import os; os.write(1, bytes([255]))"],
        cwd=tmp_path,
        timeout_seconds=5,
    )
    assert result.succeeded and result.stdout == "\ufffd"


def test_truncation_does_not_leave_secret_prefix(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("RUNNER_TEST_VALUE", "private-example-canary")
    script = "import os; print('a' * (1048576 - 8) + os.environ['RUNNER_TEST_VALUE'])"
    result = CommandRunner().run(
        [sys.executable, "-c", script],
        cwd=tmp_path,
        pass_env=("RUNNER_TEST_VALUE",),
        timeout_seconds=5,
    )
    assert result.succeeded
    assert "private" not in result.stdout
    assert "[output truncated]" in result.stdout


@pytest.mark.skipif(os.name != "posix", reason="POSIX process group cleanup")
def test_expired_group_cannot_write_after_timeout(tmp_path: Path) -> None:
    child = "import time, pathlib; time.sleep(1.6); pathlib.Path('late').touch()"
    script = (
        "import subprocess, sys, time; "
        f"subprocess.Popen([sys.executable, '-c', {child!r}]); "
        "print('started', flush=True); time.sleep(10)"
    )
    result = CommandRunner().run([sys.executable, "-c", script], cwd=tmp_path, timeout_seconds=1)
    assert result.timed_out and result.exit_code == 124
    assert "started" in result.stdout
    time.sleep(1.1)
    assert not (tmp_path / "late").exists()
    assert not negative(result)


def test_command_closing_pipes_still_has_a_deadline(tmp_path: Path) -> None:
    script = "import os, time; os.close(1); os.close(2); time.sleep(10)"
    result = CommandRunner().run([sys.executable, "-c", script], cwd=tmp_path, timeout_seconds=1)
    assert result.timed_out and result.duration_ms < 5000


def test_exact_limit_and_one_byte_over(tmp_path: Path) -> None:
    script = "import sys; sys.stdout.write('x' * 1048576); sys.stderr.write('y' * 1048577)"
    result = CommandRunner().run([sys.executable, "-c", script], cwd=tmp_path, timeout_seconds=5)
    assert result.stdout == "x" * 1048576
    assert result.stderr == "y" * 1048576 + "\n[output truncated]"


def test_spooled_fallback(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delattr(os, "killpg", raising=False)
    script = "import sys; sys.stdout.write('x' * 1048577); sys.stderr.write('ok')"
    result = CommandRunner().run([sys.executable, "-c", script], cwd=tmp_path, timeout_seconds=5)
    assert result.succeeded and result.stderr == "ok"
    assert result.stdout == "x" * 1048576 + "\n[output truncated]"
