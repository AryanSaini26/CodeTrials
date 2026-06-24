"""Command, git, and network flight recorder via PATH-injected shims."""

from codetrials.recorder.command_log import RecordedCommand, parse_command_log
from codetrials.recorder.network import NetworkAttempt, network_attempts
from codetrials.recorder.path_injection import FlightRecorder
from codetrials.recorder.shims import (
    DEFAULT_RECORDED_COMMANDS,
    install_shims,
    shim_script,
)

__all__ = [
    "DEFAULT_RECORDED_COMMANDS",
    "FlightRecorder",
    "NetworkAttempt",
    "RecordedCommand",
    "install_shims",
    "network_attempts",
    "parse_command_log",
    "shim_script",
]
