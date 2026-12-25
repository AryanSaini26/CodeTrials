"""Local agent wrapper (Phase 8).

Captures local agent / command execution as source-free telemetry. Three modes: ``fixture``
(default, fully synthetic), ``dry-run`` (categorize the command without running it), and
``local-confirmed`` (requires an explicit confirm; runs the command but captures only category and
exit/duration buckets, discarding all output). Never stores raw command output, prompts,
completions, code, diffs, file paths, or secrets.
"""

from __future__ import annotations

import shlex
import subprocess
import time
from typing import cast

from codetrials.sensor.common import make_id, sha
from codetrials.sensor.reasons import AGENT_CATEGORIES

SCHEMA_VERSION = "1.0"

RUN_MODES: tuple[str, ...] = ("fixture", "dry-run", "local-confirmed")

# Map the first command token to a command/tool category (no raw command stored).
_COMMAND_CATEGORY: dict[str, tuple[str, str]] = {
    "pytest": ("test_run", "shell"),
    "python": ("script_run", "shell"),
    "uv": ("build_run", "shell"),
    "ruff": ("lint_run", "shell"),
    "pyright": ("typecheck_run", "shell"),
    "npm": ("build_run", "shell"),
    "node": ("script_run", "shell"),
    "git": ("vcs_run", "git"),
    "gh": ("github_run", "github"),
    "curl": ("network_run", "network"),
    "wget": ("network_run", "network"),
    "psql": ("database_run", "database"),
}


def _classify(command: str) -> tuple[str, str, bool]:
    """Return (command_category, tool_category, network) for a command string."""
    try:
        tokens = shlex.split(command)
    except ValueError:
        tokens = command.split()
    head = tokens[0] if tokens else ""
    command_category, tool_category = _COMMAND_CATEGORY.get(head, ("command_run", "shell"))
    network = tool_category == "network"
    return command_category, tool_category, network


def _duration_bucket(seconds: float) -> str:
    if seconds < 1:
        return "sub_second"
    if seconds < 10:
        return "seconds"
    if seconds < 60:
        return "tens_of_seconds"
    return "minutes"


def _exit_bucket(code: int | None) -> str:
    if code is None:
        return "unknown"
    return "success" if code == 0 else "failure"


def capture(
    *, agent: str, command: str, mode: str = "fixture", confirm: bool = False,
) -> dict[str, object]:
    """Capture one local agent/command execution as a source-free telemetry event."""
    if mode not in RUN_MODES:
        mode = "fixture"
    agent_category = agent if agent in AGENT_CATEGORIES else "custom"
    command_category, tool_category, network = _classify(command)
    command_hash = sha("cmd:" + command)

    exit_bucket = "unknown"
    duration_bucket = "unknown"
    executed = False
    if mode == "local-confirmed" and confirm:
        exit_bucket, duration_bucket = _run_confirmed(command)
        executed = True
    elif mode == "fixture":
        exit_bucket, duration_bucket = "success", "seconds"

    event: dict[str, object] = {
        "event_id": make_id("ctevt", command_hash),
        "schema_version": SCHEMA_VERSION,
        "trace_id": make_id("cttrace", sha("local:" + command_hash)),
        "session_hash": sha("local-session:" + command_hash),
        "source_system": "local_agent",
        "event_category": "agent_command_run",
        "command_category": command_category,
        "agent_category": agent_category,
        "agent_identity_hash": sha("agent:" + agent),
        "tool_category": tool_category,
        "server_category": "local",
        "permission_category": "network_access" if network else "file_read",
        "credential_scope_category": "unknown",
        "data_labels": ["unknown"],
        "decision_category": "unknown",
        "risk_bucket": "medium" if network else "low",
        "duration_bucket": duration_bucket,
        "exit_status_bucket": exit_bucket,
        "file_operation_category": "unknown",
        "network_category": "network" if network else "none",
        "mode": mode,
        "executed": executed,
        "artifact_hash": command_hash,
        "created_at": "",
    }
    return {
        "source_system": "local_agent",
        "schema_version": SCHEMA_VERSION,
        "mode": mode,
        "event_count": 1,
        "events": [event],
        "state": "sensor_event_ingested",
    }


def _run_confirmed(command: str) -> tuple[str, str]:  # pragma: no cover - runs real command
    start = time.monotonic()
    try:
        tokens = shlex.split(command)
    except ValueError:
        tokens = command.split()
    try:
        proc = subprocess.run(
            tokens, capture_output=True, check=False, timeout=300)
        code: int | None = proc.returncode
    except (OSError, subprocess.SubprocessError):
        code = None
    elapsed = time.monotonic() - start
    return _exit_bucket(code), _duration_bucket(elapsed)


def explain(capture_result: object) -> str:
    if not isinstance(capture_result, dict):
        return "Local agent capture: unknown."
    data = cast("dict[str, object]", capture_result)
    events = cast("list[dict[str, object]]", data.get("events", []))
    if not events:
        return f"Local agent capture (mode {data.get('mode', 'unknown')}): no events."
    event = events[0]
    return (
        f"Local agent capture (mode {data.get('mode', 'unknown')}): "
        f"command {event.get('command_category')}, tool {event.get('tool_category')}, "
        f"exit {event.get('exit_status_bucket')}, risk {event.get('risk_bucket')}. "
        "Source-free: no raw command, output, prompt, code, diff, path, or secret is stored."
    )
