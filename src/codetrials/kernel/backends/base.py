"""The execution backend interface and its supporting value types.

A backend decides *where and how* a command runs and what isolation it provides. All
backends implement the same ``ExecutionBackend`` protocol so the runner, brokers, and
proof generator are backend-agnostic. Backends return only public-safe event data —
categories, hashes, decisions, reason codes — never raw paths, payloads, or secrets.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol, cast, runtime_checkable

from codetrials.kernel.backends.availability import BackendAvailability
from codetrials.kernel.model import (
    ExecutionCell,
    ExecutionCommand,
    ExecutionFileEvent,
    ExecutionNetworkEvent,
    ExecutionProcess,
    ExecutionResourceUsage,
    ExecutionSecretEvent,
)
from codetrials.kernel.policy import ExecutionPolicy


@dataclass(frozen=True, slots=True)
class ExecutionCellSpec:
    repo_root: Path
    workspace_root: Path
    policy: ExecutionPolicy
    backend: str
    runtime_session_id: str
    intent: str
    network_mode: str = "deny"
    secret_mode: str = "deny"


@dataclass(frozen=True, slots=True)
class ExecutionResult:
    command: ExecutionCommand
    decision: str
    exit_code: int | None
    stdout_redacted: str
    file_events: tuple[ExecutionFileEvent, ...] = ()
    network_events: tuple[ExecutionNetworkEvent, ...] = ()
    secret_events: tuple[ExecutionSecretEvent, ...] = ()
    processes: tuple[ExecutionProcess, ...] = ()
    resource_usage: ExecutionResourceUsage | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "command": self.command.to_dict(),
            "decision": self.decision,
            "exit_code": self.exit_code,
            "stdout_redacted": self.stdout_redacted,
            "file_events": [e.to_dict() for e in self.file_events],
            "network_events": [e.to_dict() for e in self.network_events],
            "secret_events": [e.to_dict() for e in self.secret_events],
            "processes": [p.to_dict() for p in self.processes],
            "resource_usage": self.resource_usage.to_dict() if self.resource_usage else None,
        }


@dataclass(frozen=True, slots=True)
class ExecutionSnapshot:
    snapshot_id: str
    cell_id: str
    created_at: str
    workspace_hash: str
    kind: str = "git"  # git | backend | none

    def to_dict(self) -> dict[str, object]:
        return {
            "snapshot_id": self.snapshot_id,
            "cell_id": self.cell_id,
            "created_at": self.created_at,
            "workspace_hash": self.workspace_hash,
            "kind": self.kind,
        }


@dataclass(frozen=True, slots=True)
class ExecutionEvent:
    """A uniform wrapper over the typed kernel events for ``collect_events``."""

    kind: str  # file | network | secret | process | command
    data: dict[str, object] = field(default_factory=lambda: cast("dict[str, object]", {}))

    def to_dict(self) -> dict[str, object]:
        return {"kind": self.kind, "data": self.data}


@runtime_checkable
class ExecutionBackend(Protocol):
    backend_id: str

    def is_available(self) -> BackendAvailability: ...

    def create_cell(self, spec: ExecutionCellSpec) -> ExecutionCell: ...

    def run_command(
        self, cell: ExecutionCell, command: ExecutionCommand, *, raw_command: str
    ) -> ExecutionResult: ...

    def snapshot(self, cell: ExecutionCell) -> ExecutionSnapshot: ...

    def restore(self, cell: ExecutionCell, snapshot: ExecutionSnapshot) -> ExecutionCell: ...

    def destroy_cell(self, cell: ExecutionCell) -> None: ...

    def collect_events(self, cell: ExecutionCell) -> list[ExecutionEvent]: ...
