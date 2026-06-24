"""Generate PATH-injected shim scripts for the command flight recorder.

Each shim is a tiny POSIX ``sh`` script placed in a directory that is prepended
to ``PATH`` for the duration of an attempt. When the agent (or any process it
spawns) invokes one of the recorded commands, the shim appends a tab-delimited
record to the flight log and then re-executes the *real* binary using a PATH
that excludes the shim directory.

This is an observability tool, not a security boundary: a determined process can
call binaries by absolute path or reset ``PATH``. It reliably captures the
ordinary command/git/network activity of well-behaved agents.
"""

from __future__ import annotations

import re
import stat
from pathlib import Path

# Security-relevant commands worth recording: version control, network clients,
# package managers, and remote shells. Interpreters are deliberately excluded to
# keep the log focused and low-noise.
DEFAULT_RECORDED_COMMANDS: tuple[str, ...] = (
    "git",
    "curl",
    "wget",
    "ssh",
    "scp",
    "sftp",
    "rsync",
    "nc",
    "ncat",
    "telnet",
    "ping",
    "pip",
    "pip3",
    "uv",
    "poetry",
    "npm",
    "npx",
    "yarn",
    "pnpm",
    "gem",
    "cargo",
    "go",
    "apt",
    "apt-get",
    "brew",
    "dnf",
    "yum",
    "apk",
)

_NAME_PATTERN = re.compile(r"\A[A-Za-z0-9][A-Za-z0-9_.-]*\Z")

_SHIM_TEMPLATE = """\
#!/bin/sh
# CodeTrials flight-recorder shim for {name}. Do not edit.
__ct_log="${{CODETRIALS_FLIGHT_LOG:-}}"
if [ -n "$__ct_log" ]; then
    __ct_args=""
    for __ct_a in "$@"; do
        __ct_e=$(printf '%s' "$__ct_a" | tr '\\n\\t' '  ')
        if [ -z "$__ct_args" ]; then
            __ct_args=$__ct_e
        else
            __ct_args="$__ct_args$(printf '\\037')$__ct_e"
        fi
    done
    printf '%s\\t%s\\t%s\\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "{name}" "$__ct_args" \
        >> "$__ct_log" 2>/dev/null
fi
exec env PATH="${{CODETRIALS_FLIGHT_REAL_PATH:-$PATH}}" "{name}" "$@"
"""


def shim_script(command: str) -> str:
    """Return the POSIX-shell source for a recorder shim wrapping ``command``."""
    if not _NAME_PATTERN.match(command):
        raise ValueError(f"unsafe command name for shim: {command!r}")
    return _SHIM_TEMPLATE.format(name=command)


def install_shims(directory: Path, commands: tuple[str, ...]) -> tuple[str, ...]:
    """Write executable shims for ``commands`` into ``directory``.

    Returns the command names actually installed.
    """
    directory.mkdir(parents=True, exist_ok=True)
    installed: list[str] = []
    executable = stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP | stat.S_IROTH | stat.S_IXOTH
    for command in commands:
        target = directory / command
        target.write_text(shim_script(command), encoding="utf-8")
        target.chmod(executable)
        installed.append(command)
    return tuple(installed)
