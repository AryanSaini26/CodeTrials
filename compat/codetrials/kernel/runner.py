"""Kernel orchestration: create cells and run commands inside them.

The runner ties together the policy, the backend, and the brokers. It is the single entry
point the CLI, API, SDK, demos, and attack suite use, so every path produces the same
public-safe events, manifests, and decisions regardless of backend.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from codetrials.kernel.backends.base import ExecutionCellSpec, ExecutionResult
from codetrials.kernel.backends.registry import resolve_backend
from codetrials.kernel.model import ExecutionCell, ExecutionCommand, content_hash
from codetrials.kernel.policy import ExecutionPolicy, compile_policy, load_policy
from codetrials.kernel.store import artifact_dir, resolve_cell


class KernelRunError(RuntimeError):
    pass


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _load_policy(repo_root: Path, policy_path: Path | None, risk_tolerance: str) -> ExecutionPolicy:
    if policy_path is not None and policy_path.is_file():
        return load_policy(policy_path)
    return compile_policy(repo_root, risk_tolerance)


def create_execution_cell(
    repo_root: Path,
    *,
    backend: str = "local-sim",
    policy_path: Path | None = None,
    risk_tolerance: str = "startup",
    intent: str = "",
    runtime_session_id: str = "adhoc",
    network_mode: str = "deny",
    secret_mode: str = "deny",
) -> ExecutionCell:
    policy = _load_policy(repo_root, policy_path, risk_tolerance)
    backend_impl = resolve_backend(backend)
    spec = ExecutionCellSpec(
        repo_root=repo_root,
        workspace_root=repo_root,
        policy=policy,
        backend=backend_impl.backend_id,
        runtime_session_id=runtime_session_id,
        intent=intent,
        network_mode=network_mode,
        secret_mode=secret_mode,
    )
    return backend_impl.create_cell(spec)


@dataclass(frozen=True, slots=True)
class RunOutcome:
    cell: ExecutionCell
    result: ExecutionResult


def run_in_cell(
    repo_root: Path, cell_ref: str, raw_command: str, *, intent: str = ""
) -> RunOutcome:
    cell = resolve_cell(repo_root, cell_ref)
    if cell is None:
        raise KernelRunError(f"no such cell: {cell_ref}")
    backend_impl = resolve_backend(cell.backend)
    command = ExecutionCommand(
        command_id=f"cmd_{content_hash(raw_command + _now())[:10]}",
        cell_id=cell.cell_id,
        category="unknown",
        command_hash=content_hash(raw_command),
        decision="allow",
        reason_codes=(),
        timestamp=_now(),
    )
    # Record the intent that motivated this command (hash only).
    if intent:
        _record_intent(repo_root, cell.cell_id, intent)
    result = backend_impl.run_command(cell, command, raw_command=raw_command)
    return RunOutcome(cell, result)


def _record_intent(repo_root: Path, cell_id: str, intent: str) -> None:
    path = artifact_dir(repo_root, cell_id) / "intent.json"
    import json

    path.write_text(
        json.dumps({"intent_hash": content_hash(intent)}) + "\n", encoding="utf-8"
    )
