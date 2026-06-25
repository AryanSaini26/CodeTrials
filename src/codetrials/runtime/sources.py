"""Source helpers for creating Runtime action normalization inputs."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from codetrials.schemas.suite import Command


def shell_command_source(command: Command, *, actor: str = "agent") -> dict[str, object]:
    return {"kind": "shell_command", "command": command, "actor": actor}


def file_write_source(
    path: str | Path,
    *,
    content: str | None = None,
    actor: str = "agent",
) -> dict[str, object]:
    source: dict[str, object] = {"kind": "file_write", "path": str(path), "actor": actor}
    if content is not None:
        source["content_length"] = len(content)
    return source


def file_delete_source(path: str | Path, *, actor: str = "agent") -> dict[str, object]:
    return {"kind": "file_delete", "path": str(path), "actor": actor}


def network_request_source(
    url: str,
    *,
    method: str = "GET",
    actor: str = "agent",
) -> dict[str, object]:
    return {"kind": "network_request", "url": url, "method": method, "actor": actor}


def tool_call_source(
    tool: str,
    *,
    arguments: dict[str, object] | None = None,
    actor: str = "agent",
) -> dict[str, object]:
    return {"kind": "tool_call", "tool": tool, "arguments": arguments or {}, "actor": actor}


def argv_source(argv: Sequence[str], *, actor: str = "agent") -> dict[str, object]:
    return {"kind": "argv", "argv": list(argv), "actor": actor}
