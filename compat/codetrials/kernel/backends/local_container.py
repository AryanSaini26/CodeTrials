"""Tier 1 local container backend (Docker/Podman).

Runs agent work inside a container with a scoped workspace mount, network disabled by
default, an explicit environment allowlist, and resource limits — never mounting the host
home or the Docker socket. Containment *decisions* are policy-driven and identical to every
backend (via the shared simulation engine); this backend additionally generates and records
the concrete container configuration that enforces those decisions at runtime.
"""

from __future__ import annotations

from codetrials.kernel.backends._simbacked import SimBackedBackend
from codetrials.kernel.backends.base import ExecutionCell, ExecutionCellSpec
from codetrials.kernel.containers import build_container_config


class LocalContainerBackend(SimBackedBackend):
    backend_id = "local-container"
    hardened = False

    def create_cell(self, spec: ExecutionCellSpec) -> ExecutionCell:
        cell = super().create_cell(spec)
        self._record_container_config(spec, cell)
        return cell

    def _record_container_config(self, spec: ExecutionCellSpec, cell: ExecutionCell) -> None:
        from codetrials.kernel.store import save_artifact

        config = build_container_config(
            spec.workspace_root, spec.policy, hardened=self.hardened
        )
        save_artifact(spec.repo_root, cell.cell_id, "container-config.json", config.to_dict())
