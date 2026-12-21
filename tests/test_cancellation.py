import os
import sys
import time
from pathlib import Path
from threading import Event, Thread

import pytest

from codetrials.runtime.runner import CommandRunner


def test_cancel_before_spawn(tmp_path: Path) -> None:
    event = Event()
    event.set()
    result = CommandRunner().run(["nonexistent"], cwd=tmp_path, timeout_seconds=1, cancel=event)
    assert result.cancelled and not result.succeeded and result.exit_code == 130


@pytest.mark.parametrize("mode", ["quiet", "closed", "flood", "descendant"])
def test_cancel_live_process(tmp_path: Path, mode: str) -> None:
    if mode == "descendant" and not hasattr(os, "killpg"):
        pytest.skip("POSIX process group")
    script = """
import os, pathlib, subprocess, sys, time
mode = sys.argv[1]
if mode == 'closed':
    os.close(1)
    os.close(2)
if mode == 'descendant':
    subprocess.Popen([sys.executable, '-c',
        "import time,pathlib;time.sleep(0.6);pathlib.Path('leaked').touch()"])
pathlib.Path('ready').touch()
if mode == 'flood':
    while True:
        os.write(1, b'x'*65536)
        os.write(2, b'y'*65536)
time.sleep(20)
"""
    event = Event()

    def signal() -> None:
        end = time.monotonic() + 4
        while not (tmp_path / "ready").exists() and time.monotonic() < end:
            time.sleep(0.01)
        time.sleep(0.05)
        event.set()

    thread = Thread(target=signal)
    thread.start()
    result = CommandRunner().run(
        [sys.executable, "-c", script, mode], cwd=tmp_path, timeout_seconds=8, cancel=event
    )
    thread.join()
    assert (tmp_path / "ready").exists()
    assert result.cancelled and not result.timed_out and not result.succeeded
    assert result.exit_code == 130 and result.stdout == result.stderr == ""
    if mode == "descendant":
        time.sleep(0.75)
        assert not (tmp_path / "leaked").exists()


def test_real_exit_130_is_not_cancellation(tmp_path: Path) -> None:
    result = CommandRunner().run(
        [sys.executable, "-c", "exit(130)"], cwd=tmp_path, timeout_seconds=5, cancel=Event()
    )
    assert result.exit_code == 130 and not result.cancelled
