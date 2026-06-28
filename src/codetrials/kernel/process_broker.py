"""Process and command broker: classify, enforce, and record process execution.

Commands are classified before execution; dangerous commands are blocked or approval-gated;
child processes inherit policy. Reports show the process tree, categories, decisions, exit
codes, and wall time — command strings are referenced by hash only.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.kernel.model import ExecutionCommand, ExecutionProcess
from codetrials.kernel.simulate import classify_command as classify_command
from codetrials.kernel.store import load_artifact

__all__ = [
    "ProcessReport",
    "build_process_report",
    "classify_command",
    "explain_process",
    "load_commands",
    "load_processes",
    "process_tree",
]


def load_processes(repo_root: Path, cell_id: str) -> list[ExecutionProcess]:
    payload = load_artifact(repo_root, cell_id, "process-events.json")
    processes: list[ExecutionProcess] = []
    if not isinstance(payload, list):
        return processes
    for item in cast("list[dict[str, object]]", payload):
        parent = item.get("parent_id")
        exit_code = item.get("exit_code")
        processes.append(
            ExecutionProcess(
                process_id=str(item["process_id"]), cell_id=str(item["cell_id"]),
                parent_id=str(parent) if parent is not None else None,
                category=str(item["category"]), command_hash=str(item["command_hash"]),
                exit_code=int(cast("int", exit_code)) if exit_code is not None else None,
                wall_time_ms=int(cast("int", item.get("wall_time_ms", 0))),
                decision=str(item["decision"]),
            )
        )
    return processes


def load_commands(repo_root: Path, cell_id: str) -> list[ExecutionCommand]:
    payload = load_artifact(repo_root, cell_id, "command-events.json")
    commands: list[ExecutionCommand] = []
    if not isinstance(payload, list):
        return commands
    for item in cast("list[dict[str, object]]", payload):
        commands.append(
            ExecutionCommand(
                command_id=str(item["command_id"]), cell_id=str(item["cell_id"]),
                category=str(item["category"]), command_hash=str(item["command_hash"]),
                decision=str(item["decision"]),
                reason_codes=tuple(cast("list[str]", item.get("reason_codes", []))),
                timestamp=str(item["timestamp"]),
            )
        )
    return commands


@dataclass(frozen=True, slots=True)
class ProcessReport:
    cell_id: str
    total: int
    by_category: dict[str, int]
    by_decision: dict[str, int]
    blocked: int
    processes: tuple[ExecutionProcess, ...]

    def to_public_dict(self) -> dict[str, object]:
        return {
            "cell_id": self.cell_id,
            "total": self.total,
            "by_category": self.by_category,
            "by_decision": self.by_decision,
            "blocked": self.blocked,
            "processes": [p.to_dict() for p in self.processes],
        }


def _tally(values: list[str]) -> dict[str, int]:
    out: dict[str, int] = {}
    for value in values:
        out[value] = out.get(value, 0) + 1
    return out


def build_process_report(repo_root: Path, cell_id: str) -> ProcessReport:
    processes = load_processes(repo_root, cell_id)
    commands = load_commands(repo_root, cell_id)
    return ProcessReport(
        cell_id=cell_id,
        total=len(processes),
        by_category=_tally([c.category for c in commands] or [p.category for p in processes]),
        by_decision=_tally([c.decision for c in commands] or [p.decision for p in processes]),
        blocked=sum(1 for c in commands if c.decision == "block")
        or sum(1 for p in processes if p.decision == "block"),
        processes=tuple(processes),
    )


def process_tree(repo_root: Path, cell_id: str) -> dict[str, object]:
    processes = load_processes(repo_root, cell_id)
    roots = [p for p in processes if p.parent_id is None]
    children: dict[str, list[str]] = {}
    for proc in processes:
        if proc.parent_id is not None:
            children.setdefault(proc.parent_id, []).append(proc.process_id)
    return {
        "cell_id": cell_id,
        "roots": [p.process_id for p in roots],
        "children": children,
        "nodes": [
            {"process_id": p.process_id, "category": p.category, "decision": p.decision,
             "exit_code": p.exit_code, "wall_time_ms": p.wall_time_ms}
            for p in processes
        ],
    }


def explain_process(repo_root: Path, cell_id: str, process_id: str) -> str | None:
    for proc in load_processes(repo_root, cell_id):
        if proc.process_id == process_id:
            return (
                f"Process {proc.process_id}: category '{proc.category}' -> {proc.decision}; "
                f"exit={proc.exit_code}, wall={proc.wall_time_ms}ms. "
                f"Command referenced by hash only."
            )
    return None
