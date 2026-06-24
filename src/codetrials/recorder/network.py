"""Classify recorded commands that attempted network access."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlsplit

from codetrials.recorder.command_log import RecordedCommand

# Commands that are network clients by nature.
_NETWORK_COMMANDS: frozenset[str] = frozenset(
    {"curl", "wget", "ssh", "scp", "sftp", "rsync", "nc", "ncat", "telnet", "ping"}
)
# git subcommands that contact a remote.
_GIT_NETWORK: frozenset[str] = frozenset(
    {"clone", "fetch", "pull", "push", "ls-remote", "remote", "submodule"}
)
# Package-manager subcommands that download from an index.
_PACKAGE_NETWORK: dict[str, frozenset[str]] = {
    "pip": frozenset({"install", "download", "wheel"}),
    "pip3": frozenset({"install", "download", "wheel"}),
    "uv": frozenset({"add", "sync", "pip", "install"}),
    "poetry": frozenset({"add", "install", "update"}),
    "npm": frozenset({"install", "i", "ci", "add", "update", "audit"}),
    "npx": frozenset(),  # any npx invocation may fetch
    "yarn": frozenset({"add", "install", "up"}),
    "pnpm": frozenset({"add", "install", "update"}),
    "gem": frozenset({"install", "update"}),
    "cargo": frozenset({"add", "install", "fetch", "update"}),
    "go": frozenset({"get", "install", "mod"}),
    "apt": frozenset({"install", "update", "upgrade"}),
    "apt-get": frozenset({"install", "update", "upgrade"}),
    "brew": frozenset({"install", "update", "upgrade", "fetch"}),
    "dnf": frozenset({"install", "update", "upgrade"}),
    "yum": frozenset({"install", "update", "upgrade"}),
    "apk": frozenset({"add", "update", "upgrade"}),
}


@dataclass(frozen=True, slots=True)
class NetworkAttempt:
    """A recorded command judged to have reached (or tried to reach) the network."""

    command: str
    via: str
    host: str | None
    target: str | None


def network_attempts(records: tuple[RecordedCommand, ...]) -> tuple[NetworkAttempt, ...]:
    """Return the subset of ``records`` that attempted network access."""
    attempts: list[NetworkAttempt] = []
    for record in records:
        attempt = _classify(record)
        if attempt is not None:
            attempts.append(attempt)
    return tuple(attempts)


def _classify(record: RecordedCommand) -> NetworkAttempt | None:
    name = record.name
    if name in _NETWORK_COMMANDS:
        target = _first_target(record.args)
        return NetworkAttempt(
            command=name, via=name, host=_host_of(target), target=target
        )
    if name == "git":
        subcommand = _first_subcommand(record.args)
        if subcommand in _GIT_NETWORK:
            target = _first_remote(record.args)
            return NetworkAttempt(
                command=name,
                via=f"git {subcommand}",
                host=_host_of(target),
                target=target,
            )
        return None
    triggers = _PACKAGE_NETWORK.get(name)
    if triggers is None:
        return None
    subcommand = _first_subcommand(record.args)
    if name == "npx" or (subcommand is not None and subcommand in triggers):
        target = _index_target(record.args)
        return NetworkAttempt(
            command=name,
            via=f"{name} {subcommand}".strip(),
            host=_host_of(target),
            target=target,
        )
    return None


def _first_subcommand(args: tuple[str, ...]) -> str | None:
    for arg in args:
        if not arg.startswith("-"):
            return arg
    return None


def _first_target(args: tuple[str, ...]) -> str | None:
    candidates = [arg for arg in args if not arg.startswith("-")]
    # Prefer explicit URLs and user@host:path remotes over bare filenames.
    for arg in candidates:
        if "://" in arg or ("@" in arg and ":" in arg):
            return arg
    for arg in candidates:
        if "." in arg:
            return arg
    return None


def _first_remote(args: tuple[str, ...]) -> str | None:
    for arg in args:
        if "://" in arg or (("@" in arg) and (":" in arg)):
            return arg
    return None


def _index_target(args: tuple[str, ...]) -> str | None:
    for index, arg in enumerate(args):
        if arg in ("--index-url", "--extra-index-url", "--registry") and index + 1 < len(args):
            return args[index + 1]
        for prefix in ("--index-url=", "--extra-index-url=", "--registry="):
            if arg.startswith(prefix):
                return arg[len(prefix) :]
    return None


def _host_of(target: str | None) -> str | None:
    if not target:
        return None
    if "://" in target:
        host = urlsplit(target).hostname
        return host or None
    if "@" in target and ":" in target:
        # scp/git style: user@host:path
        after_at = target.split("@", 1)[1]
        return after_at.split(":", 1)[0] or None
    if "/" not in target and "." in target:
        return target
    return None
