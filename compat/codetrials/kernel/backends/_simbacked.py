"""Shared base for backends whose containment decisions are policy-driven.

Every backend makes the *same* policy decisions (the brokers are backend-independent);
backends differ only in the isolation mechanism and whether they execute commands for
real. This base provides the simulated decision path. Container and microVM backends
extend it in their own phases to add real execution and stronger isolation.
"""

from __future__ import annotations

from codetrials.kernel.backends.availability import BackendAvailability, backend_availability
from codetrials.kernel.backends.base import (
    ExecutionCell,
    ExecutionCellSpec,
    ExecutionEvent,
    ExecutionResult,
    ExecutionSnapshot,
)
from codetrials.kernel.backends.local_sim import LocalSimBackend
from codetrials.kernel.model import ExecutionCommand


class SimBackedBackend:
    """A backend that reuses the simulation decision path under a distinct id."""

    backend_id = "local-sim"

    def __init__(self) -> None:
        self._sim = LocalSimBackend()
        self._sim.backend_id = self.backend_id

    def is_available(self) -> BackendAvailability:
        return backend_availability(self.backend_id)

    def _require_available(self) -> None:
        availability = self.is_available()
        if not availability.available:
            raise RuntimeError(
                f"{self.backend_id} unavailable: {availability.reason}. "
                f"{availability.setup_instructions}"
            )

    def create_cell(self, spec: ExecutionCellSpec) -> ExecutionCell:
        self._require_available()
        return self._sim.create_cell(spec)

    def run_command(
        self, cell: ExecutionCell, command: ExecutionCommand, *, raw_command: str
    ) -> ExecutionResult:
        return self._sim.run_command(cell, command, raw_command=raw_command)

    def snapshot(self, cell: ExecutionCell) -> ExecutionSnapshot:
        return self._sim.snapshot(cell)

    def restore(self, cell: ExecutionCell, snapshot: ExecutionSnapshot) -> ExecutionCell:
        return self._sim.restore(cell, snapshot)

    def destroy_cell(self, cell: ExecutionCell) -> None:
        self._sim.destroy_cell(cell)

    def collect_events(self, cell: ExecutionCell) -> list[ExecutionEvent]:
        return self._sim.collect_events(cell)
