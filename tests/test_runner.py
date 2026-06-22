from __future__ import annotations

import os
import sys
from pathlib import Path

from codetrials.runtime import CommandRunner, normalize_command


def test_normalizes_string_and_list_commands() -> None:
    assert normalize_command('python -c "print(1)"') == ("python", "-c", "print(1)")
    assert normalize_command(["python", "-V"]) == ("python", "-V")


def test_captures_output_exit_and_duration(tmp_path: Path) -> None:
    result = CommandRunner().run(
        [sys.executable, "-c", "import sys; print('out'); print('err', file=sys.stderr)"],
        cwd=tmp_path,
        timeout_seconds=5,
    )

    assert result.succeeded
    assert result.stdout == "out\n"
    assert result.stderr == "err\n"
    assert result.duration_ms >= 0


def test_times_out_command(tmp_path: Path) -> None:
    result = CommandRunner().run(
        [sys.executable, "-c", "import time; time.sleep(2)"],
        cwd=tmp_path,
        timeout_seconds=1,
    )

    assert result.exit_code == 124
    assert result.timed_out


def test_redacts_explicitly_passed_environment_values(
    tmp_path: Path, monkeypatch: object
) -> None:
    del monkeypatch
    os.environ["CODETRIALS_TEST_SECRET"] = "very-secret-value"
    try:
        result = CommandRunner().run(
            [sys.executable, "-c", "import os; print(os.environ['CODETRIALS_TEST_SECRET'])"],
            cwd=tmp_path,
            timeout_seconds=5,
            pass_env=["CODETRIALS_TEST_SECRET"],
        )
    finally:
        del os.environ["CODETRIALS_TEST_SECRET"]

    assert result.stdout == "[REDACTED]\n"

