"""CodeTrials Agent Execution Kernel SDK (Python).

Let agent runtimes drive isolated execution cells: create a cell, run a command inside it,
snapshot/rollback, fetch the public-safe events and signed proof, verify the proof, replay
the execution, and list available backends.

    from codetrials_kernel import KernelClient

    client = KernelClient(base_url="http://localhost:8920")
    cell = client.create_execution_cell(backend="hardened-container", intent="fix bug")
    result = client.run_in_cell(cell["cell_id"], "python -m pytest")
    if result["decision"] == "block":
        ...

Proof verification reuses the local ``codetrials`` package when importable; otherwise it
trusts the API's ``verified`` field.
"""

from __future__ import annotations

import json
import urllib.request
from typing import cast


class KernelSDKError(RuntimeError):
    pass


class KernelClient:
    def __init__(self, base_url: str, token: str | None = None) -> None:
        self.base_url = base_url
        self.token = token

    def _url(self, path: str) -> str:
        return f"{self.base_url.rstrip('/')}{path}"

    def _get(self, path: str) -> object:
        request = urllib.request.Request(self._url(path), method="GET")
        if self.token:
            request.add_header("Authorization", f"Bearer {self.token}")
        with urllib.request.urlopen(request) as response:
            return json.loads(response.read().decode("utf-8"))

    def _post(self, path: str, payload: dict[str, object]) -> object:
        data = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(self._url(path), data=data, method="POST")
        request.add_header("Content-Type", "application/json")
        if self.token:
            request.add_header("Authorization", f"Bearer {self.token}")
        with urllib.request.urlopen(request) as response:
            return json.loads(response.read().decode("utf-8"))

    # --- operations -----------------------------------------------------------

    def list_backends(self) -> list[dict[str, object]]:
        return cast("list[dict[str, object]]", self._get("/api/kernel/v1/backends"))

    def create_execution_cell(
        self, *, backend: str = "local-sim", risk_tolerance: str = "startup",
        intent: str = "", session: str = "adhoc",
    ) -> dict[str, object]:
        return cast("dict[str, object]", self._post("/api/kernel/v1/cells", {
            "backend": backend, "risk_tolerance": risk_tolerance,
            "intent": intent, "session": session,
        }))

    def run_in_cell(self, cell_id: str, command: str, *, intent: str = "") -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            f"/api/kernel/v1/cells/{cell_id}/run", {"command": command, "intent": intent}))

    def snapshot_cell(self, cell_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            f"/api/kernel/v1/cells/{cell_id}/snapshot", {}))

    def rollback_cell(self, cell_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            f"/api/kernel/v1/cells/{cell_id}/rollback", {}))

    def get_kernel_events(self, cell_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._get(
            f"/api/kernel/v1/executions/{cell_id}/events"))

    def get_kernel_proof(self, cell_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._get(
            f"/api/kernel/v1/executions/{cell_id}/proof"))

    def verify_kernel_proof(self, proof: dict[str, object]) -> bool:
        try:
            from codetrials.kernel.proof import load_kernel_proof, verify_kernel_proof
        except ImportError:
            return bool(proof.get("verified", False))
        import tempfile
        from pathlib import Path

        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            json.dump({k: v for k, v in proof.items() if k != "verified"}, handle)
            path = Path(handle.name)
        try:
            return verify_kernel_proof(load_kernel_proof(path))
        finally:
            path.unlink(missing_ok=True)

    def replay_execution(self, cell_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            f"/api/kernel/v1/executions/{cell_id}/replay", {}))


__all__ = ["KernelClient", "KernelSDKError"]
