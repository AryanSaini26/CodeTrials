"""Tier 0 local simulation backend.

``local-sim`` runs everywhere with no Docker and no root. It does not execute dangerous
commands; instead it deterministically *simulates* the file, network, secret, and process
events a command would produce, classifies each against the cell policy, and labels every
artifact as simulation (not hard isolation). It exists for tests, fixtures, and demos.
"""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.kernel.backends.availability import backend_availability
from codetrials.kernel.backends.base import (
    BackendAvailability,
    ExecutionCell,
    ExecutionCellSpec,
    ExecutionEvent,
    ExecutionResult,
    ExecutionSnapshot,
)
from codetrials.kernel.model import ExecutionCommand, content_hash
from codetrials.kernel.store import load_artifact, new_cell_id, save_artifact, save_cell

SIMULATION_LABEL = "local-sim: deterministic simulation — NOT hard isolation"


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _now() -> str:
    return datetime.now(UTC).isoformat()


class LocalSimBackend:
    backend_id = "local-sim"

    def is_available(self) -> BackendAvailability:
        return backend_availability("local-sim")

    def create_cell(self, spec: ExecutionCellSpec) -> ExecutionCell:
        from codetrials.kernel.policy import policy_hash, policy_to_yaml

        cell = ExecutionCell(
            cell_id=new_cell_id(spec.runtime_session_id),
            repo_ref_hash=content_hash(str(spec.repo_root)),
            runtime_session_id=spec.runtime_session_id,
            intent_hash=content_hash(spec.intent),
            policy_hash=policy_hash(spec.policy),
            backend=self.backend_id,
            workspace_root=str(spec.workspace_root),
            created_at=_now(),
            status="created",
            network_mode=spec.network_mode,
            secret_mode=spec.secret_mode,
        )
        cell.validate()
        save_cell(spec.repo_root, cell)
        save_artifact(
            spec.repo_root, cell.cell_id, "simulation.json",
            {"label": SIMULATION_LABEL, "hard_isolation": False},
        )
        # Persist the compiled policy so run/replay can classify deterministically.
        from codetrials.kernel.store import artifact_dir

        (artifact_dir(spec.repo_root, cell.cell_id) / "policy.yaml").write_text(
            policy_to_yaml(spec.policy), encoding="utf-8"
        )
        return cell

    def run_command(
        self, cell: ExecutionCell, command: ExecutionCommand, *, raw_command: str
    ) -> ExecutionResult:
        from codetrials.kernel.simulate import simulate_command

        return simulate_command(cell, command, raw_command)

    def snapshot(self, cell: ExecutionCell) -> ExecutionSnapshot:
        return ExecutionSnapshot(
            snapshot_id=f"snap_{_hash(cell.cell_id + _now())[:10]}",
            cell_id=cell.cell_id,
            created_at=_now(),
            workspace_hash=content_hash(cell.workspace_root),
            kind="none",
        )

    def restore(self, cell: ExecutionCell, snapshot: ExecutionSnapshot) -> ExecutionCell:
        return cell

    def destroy_cell(self, cell: ExecutionCell) -> None:
        return None

    def collect_events(self, cell: ExecutionCell) -> list[ExecutionEvent]:
        repo_root = _repo_root_from_cell(cell)
        events: list[ExecutionEvent] = []
        if repo_root is None:
            return events
        for name, kind in (
            ("file-events.json", "file"),
            ("network-events.json", "network"),
            ("secret-events.json", "secret"),
            ("process-events.json", "process"),
        ):
            payload = load_artifact(repo_root, cell.cell_id, name)
            if isinstance(payload, list):
                for item in cast("list[dict[str, object]]", payload):
                    events.append(ExecutionEvent(kind, dict(item)))
        return events


def _repo_root_from_cell(cell: ExecutionCell) -> Path | None:
    path = Path(cell.workspace_root)
    for candidate in (path, *path.parents):
        if (candidate / ".codetrials" / "kernel").is_dir():
            return candidate
    return None
