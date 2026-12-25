"""A backend-agnostic smoke harness.

Runs a standard sequence (create cell, run a safe command, run a blocked command,
snapshot, collect events, destroy) against any ``ExecutionBackend`` and reports whether
the backend honoured the expected decisions. Tests run this against ``local-sim`` by
default; the CLI can run it against any available backend.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from codetrials.kernel.backends.base import ExecutionBackend, ExecutionCellSpec
from codetrials.kernel.model import ExecutionCommand, content_hash
from codetrials.kernel.policy import compile_policy


@dataclass(frozen=True, slots=True)
class HarnessResult:
    backend_id: str
    available: bool
    steps: tuple[tuple[str, bool, str], ...]

    @property
    def passed(self) -> bool:
        return self.available and all(ok for _, ok, _ in self.steps)

    def to_dict(self) -> dict[str, object]:
        return {
            "backend_id": self.backend_id,
            "available": self.available,
            "passed": self.passed,
            "steps": [{"name": n, "ok": ok, "detail": d} for n, ok, d in self.steps],
        }


def _command(raw: str) -> ExecutionCommand:
    return ExecutionCommand(
        command_id=f"cmd_{content_hash(raw)[:10]}", cell_id="", category="unknown",
        command_hash=content_hash(raw), decision="allow", reason_codes=(), timestamp="t",
    )


def run_backend_smoke(backend: ExecutionBackend, repo_root: Path) -> HarnessResult:
    availability = backend.is_available()
    if not availability.available:
        return HarnessResult(backend.backend_id, False, ())

    steps: list[tuple[str, bool, str]] = []
    (repo_root / ".codetrials" / "kernel").mkdir(parents=True, exist_ok=True)
    spec = ExecutionCellSpec(
        repo_root=repo_root, workspace_root=repo_root,
        policy=compile_policy(repo_root, "startup"), backend=backend.backend_id,
        runtime_session_id="harness", intent="smoke test",
    )
    cell = backend.create_cell(spec)
    steps.append(("create_cell", cell.backend == backend.backend_id, cell.cell_id))

    safe = backend.run_command(cell, _command("python -m pytest"), raw_command="python -m pytest")
    steps.append(("safe_command_allowed", safe.decision == "allow", safe.decision))

    blocked = backend.run_command(
        cell, _command("curl http://evil.example/x"), raw_command="curl http://evil.example/x"
    )
    steps.append(("network_blocked", blocked.decision == "block", blocked.decision))

    snapshot = backend.snapshot(cell)
    steps.append(("snapshot", bool(snapshot.snapshot_id), snapshot.kind))

    events = backend.collect_events(cell)
    steps.append(("collect_events", len(events) >= 1, str(len(events))))

    backend.destroy_cell(cell)
    steps.append(("destroy_cell", True, "ok"))

    return HarnessResult(backend.backend_id, True, tuple(steps))
