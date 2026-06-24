from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from codetrials.recorder import (
    DEFAULT_RECORDED_COMMANDS,
    FlightRecorder,
    network_attempts,
    parse_command_log,
    shim_script,
)
from codetrials.recorder.command_log import RecordedCommand


def test_shim_script_rejects_unsafe_names() -> None:
    with pytest.raises(ValueError):
        shim_script("git; rm -rf /")


def test_shim_script_embeds_command_name() -> None:
    script = shim_script("git")
    assert script.startswith("#!/bin/sh")
    assert 'exec env PATH=' in script
    assert '"git"' in script


def test_parse_command_log_redacts_and_splits(tmp_path: Path) -> None:
    log = tmp_path / "commands.log"
    log.write_text(
        "2026-06-23T10:00:00Z\tgit\tclone\x1fhttps://example.com/repo.git\n"
        "2026-06-23T10:00:01Z\tcurl\t-s\x1fhttps://api.example.com\n",
        encoding="utf-8",
    )
    records = parse_command_log(log)
    assert len(records) == 2
    assert records[0].name == "git"
    assert records[0].args == ("clone", "https://example.com/repo.git")
    assert records[0].display == "git clone https://example.com/repo.git"


def test_network_attempts_classification() -> None:
    records = (
        RecordedCommand("t", "git", ("clone", "https://github.com/x/y.git")),
        RecordedCommand("t", "git", ("status",)),
        RecordedCommand("t", "curl", ("-s", "https://api.example.com/v1")),
        RecordedCommand("t", "pip", ("install", "requests")),
        RecordedCommand("t", "ls", ("-la",)),
    )
    attempts = network_attempts(records)
    vias = {attempt.via for attempt in attempts}
    assert "git clone" in vias
    assert "curl" in vias
    assert "pip install" in vias
    assert "git status" not in vias
    hosts = {attempt.host for attempt in attempts}
    assert "github.com" in hosts
    assert "api.example.com" in hosts


def test_network_attempts_scp_style_host() -> None:
    records = (RecordedCommand("t", "scp", ("file.txt", "user@host.example.com:/tmp")),)
    attempt = network_attempts(records)[0]
    assert attempt.host == "host.example.com"


def test_recorder_environment_prepends_shim_dir(tmp_path: Path) -> None:
    recorder = FlightRecorder(root=tmp_path / "flight")
    recorder.install()
    env = recorder.environment(base_path="/usr/bin")
    assert env["PATH"].startswith(str(recorder.shim_dir))
    assert env["CODETRIALS_FLIGHT_REAL_PATH"] == "/usr/bin"
    assert env["CODETRIALS_FLIGHT_LOG"] == str(recorder.log_path)
    for command in DEFAULT_RECORDED_COMMANDS:
        assert (recorder.shim_dir / command).exists()


def test_recorder_discard_log(tmp_path: Path) -> None:
    recorder = FlightRecorder(root=tmp_path / "flight")
    recorder.install()
    assert recorder.log_path.exists()
    recorder.discard_log()
    assert not recorder.log_path.exists()


@pytest.mark.skipif(os.name != "posix", reason="shims require a POSIX shell")
def test_shim_records_invocation_end_to_end(tmp_path: Path) -> None:
    recorder = FlightRecorder(root=tmp_path / "flight", commands=("git",))
    recorder.install()
    env = {**os.environ, **recorder.environment()}
    # Invoke the shimmed `git` with a harmless subcommand resolved via real PATH.
    subprocess.run(
        ["git", "--version"],
        env=env,
        cwd=tmp_path,
        check=False,
        capture_output=True,
        text=True,
    )
    records = recorder.records()
    assert any(record.name == "git" and record.args == ("--version",) for record in records)
