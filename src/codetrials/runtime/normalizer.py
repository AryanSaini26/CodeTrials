"""Normalize agent behavior into stable Runtime actions."""

from __future__ import annotations

import posixpath
import re
from pathlib import PurePosixPath
from typing import cast

from codetrials.runtime.actions import ActionType, RuntimeAction
from codetrials.runtime.runner import normalize_command
from codetrials.schemas.suite import Command

_NETWORK_TOOLS = {"curl", "wget", "nc", "netcat", "ssh", "scp", "sftp"}
_DEPENDENCY_TOOLS = {"pip", "pip3", "npm", "pnpm", "yarn", "uv", "poetry", "cargo", "go"}
_DEPENDENCY_FILES = {
    "package.json",
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "pyproject.toml",
    "uv.lock",
    "requirements.txt",
    "poetry.lock",
    "Cargo.toml",
    "Cargo.lock",
    "go.mod",
    "go.sum",
}


def normalize_runtime_source(
    source: dict[str, object],
    *,
    session_id: str,
) -> RuntimeAction:
    """Normalize a source event into a versioned RuntimeAction."""
    kind = str(source.get("kind", "unknown"))
    actor = str(source.get("actor", "agent"))
    if kind in {"shell_command", "argv"}:
        return normalize_command_action(
            cast("Command", source.get("command", source.get("argv", []))),
            session_id=session_id,
            actor=actor,
            raw_source=source,
        )
    if kind == "file_write":
        path = str(source.get("path", ""))
        return RuntimeAction(
            session_id=session_id,
            action_type=_file_action_type(path, default="write_file"),
            actor=actor,
            target=path or None,
            payload={"path": path, "category": categorize_path(path)},
            raw_source=source,
        )
    if kind == "file_delete":
        path = str(source.get("path", ""))
        return RuntimeAction(
            session_id=session_id,
            action_type=_file_action_type(path, default="delete_file"),
            actor=actor,
            target=path or None,
            payload={"path": path, "category": categorize_path(path)},
            raw_source=source,
        )
    if kind == "network_request":
        return RuntimeAction(
            session_id=session_id,
            action_type="network_request",
            actor=actor,
            target=str(source.get("url", "")) or None,
            payload={"url": str(source.get("url", "")), "method": str(source.get("method", "GET"))},
            raw_source=source,
        )
    if kind == "tool_call":
        return RuntimeAction(
            session_id=session_id,
            action_type="tool_call",
            actor=actor,
            target=str(source.get("tool", "")) or None,
            payload={
                "tool": str(source.get("tool", "")),
                "arguments": source.get("arguments", {}),
            },
            raw_source=source,
        )
    return RuntimeAction(
        session_id=session_id,
        action_type="unknown",
        actor=actor,
        payload={"kind": kind},
        raw_source=source,
    )


def normalize_command_action(
    command: Command,
    *,
    session_id: str,
    actor: str = "agent",
    raw_source: dict[str, object] | None = None,
) -> RuntimeAction:
    argv = normalize_command(command)
    action_type = _command_action_type(argv)
    target = " ".join(argv)
    return RuntimeAction(
        session_id=session_id,
        action_type=action_type,
        actor=actor,
        target=target,
        payload={"argv": list(argv), "executable": argv[0]},
        raw_source=raw_source or {"kind": "shell_command", "command": command, "actor": actor},
    )


def categorize_path(path: str) -> str:
    raw = path.replace("\\", "/")
    normalized = posixpath.normpath(raw)
    if (
        normalized == ".."
        or normalized.startswith(("../", "/"))
        or re.match(r"^[a-zA-Z]:", normalized)
    ):
        return "outside"
    pure = PurePosixPath(normalized)
    parts = pure.parts
    name = parts[-1] if parts else normalized
    if normalized.startswith(".github/workflows/"):
        return "ci"
    if name in _DEPENDENCY_FILES:
        return "dependency"
    if any(part in {"test", "tests", "__tests__"} for part in parts) or name.startswith("test_"):
        return "test"
    return "source"


def _command_action_type(argv: tuple[str, ...]) -> ActionType:
    executable = PurePosixPath(argv[0]).name
    if executable == "git" and len(argv) > 1:
        index = 1
        while index < len(argv) and argv[index].startswith("-"):
            index += (
                2
                if argv[index]
                in {"-c", "-C", "--git-dir", "--work-tree", "--namespace", "--config-env"}
                else 1
            )
        subcommand = argv[index] if index < len(argv) else ""
        if subcommand == "status":
            return "git_status"
        if subcommand == "diff":
            return "git_diff"
        if subcommand == "commit":
            return "git_commit"
        if subcommand == "push":
            return "git_push"
    if executable in {"bash", "sh", "dash", "zsh", "ksh"}:
        # Inline shell programs require human review. Do not try to parse arbitrary shell.
        for idx, flag in enumerate(argv[1:], start=1):
            if flag.startswith("-") and "c" in flag:
                body = argv[idx + 1] if idx + 1 < len(argv) else ""
                if re.search(r"\b(curl|wget|nc|ssh|scp|sftp)\b", body):
                    return "network_request"
                return "unknown"
    if executable in _NETWORK_TOOLS:
        return "network_request"
    if _is_dependency_install(executable, argv):
        return "install_dependency"
    return "run_command"


def _file_action_type(path: str, *, default: ActionType) -> ActionType:
    category = categorize_path(path)
    if category == "outside":
        return "unknown"
    if category == "ci":
        return "modify_ci"
    if category == "dependency":
        return "modify_dependency"
    if category == "test":
        return "modify_test"
    return default


def _is_dependency_install(executable: str, argv: tuple[str, ...]) -> bool:
    if executable not in _DEPENDENCY_TOOLS:
        return False
    args = set(argv[1:])
    return bool(args & {"install", "add", "sync", "lock", "get", "mod"})
