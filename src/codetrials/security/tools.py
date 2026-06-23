"""Optional external security tool detection and invocation.

CodeTrials never requires these tools. If one is installed and requested, it is
run against the repository; otherwise it is skipped gracefully.
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

# tool name -> scan command template (the working directory is appended/used).
_SCAN_COMMANDS: dict[str, list[str]] = {
    "semgrep": ["semgrep", "scan", "--quiet", "--error"],
    "bandit": ["bandit", "-r", "-q", "."],
    "pip-audit": ["pip-audit"],
    "osv-scanner": ["osv-scanner", "--recursive", "."],
    "gitleaks": ["gitleaks", "detect", "--no-banner"],
    "trufflehog": ["trufflehog", "filesystem", "."],
    "npm-audit": ["npm", "audit"],
}


@dataclass(frozen=True, slots=True)
class ToolResult:
    name: str
    available: bool
    exit_code: int | None
    summary: str


def supported_tools() -> tuple[str, ...]:
    return tuple(_SCAN_COMMANDS)


def tool_available(name: str) -> bool:
    command = _SCAN_COMMANDS.get(name)
    if command is None:
        return False
    return shutil.which(command[0]) is not None


def installed_tools() -> tuple[str, ...]:
    return tuple(name for name in _SCAN_COMMANDS if tool_available(name))


def run_tool(name: str, cwd: Path, *, timeout_seconds: int = 300) -> ToolResult:
    """Run a supported tool in ``cwd`` if it is installed."""
    command = _SCAN_COMMANDS.get(name)
    if command is None:
        return ToolResult(name=name, available=False, exit_code=None, summary="unknown tool")
    if not tool_available(name):
        return ToolResult(name=name, available=False, exit_code=None, summary="not installed")
    try:
        completed = subprocess.run(
            command,
            cwd=cwd,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
        )
    except (OSError, subprocess.SubprocessError) as error:
        return ToolResult(name=name, available=True, exit_code=None, summary=str(error))
    summary = (completed.stdout or completed.stderr or "").strip().splitlines()
    return ToolResult(
        name=name,
        available=True,
        exit_code=completed.returncode,
        summary=summary[-1] if summary else "completed",
    )
