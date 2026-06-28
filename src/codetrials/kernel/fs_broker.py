"""Filesystem broker: controls and records file reads/writes/deletes in a cell.

Reads stored file events for a cell and produces public-safe reports — path *categories*
and path *hashes* only, never raw paths. Secret-like reads are blocked by default; CI,
auth, payment, and infra writes are policy-controlled. The categorizer is shared with the
simulation engine so decisions are consistent across backends.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.kernel.model import ExecutionFileEvent
from codetrials.kernel.simulate import categorize_path as categorize_path
from codetrials.kernel.store import load_artifact

__all__ = [
    "FilesystemReport",
    "build_filesystem_report",
    "categorize_path",
    "explain_file_event",
    "filesystem_diff",
    "load_file_events",
]


def load_file_events(repo_root: Path, cell_id: str) -> list[ExecutionFileEvent]:
    payload = load_artifact(repo_root, cell_id, "file-events.json")
    events: list[ExecutionFileEvent] = []
    if not isinstance(payload, list):
        return events
    for item in cast("list[dict[str, object]]", payload):
        events.append(
            ExecutionFileEvent(
                event_id=str(item["event_id"]), cell_id=str(item["cell_id"]),
                operation=str(item["operation"]), path_category=str(item["path_category"]),
                path_hash=str(item["path_hash"]), decision=str(item["decision"]),
                reason_codes=tuple(cast("list[str]", item.get("reason_codes", []))),
                timestamp=str(item["timestamp"]),
            )
        )
    return events


@dataclass(frozen=True, slots=True)
class FilesystemReport:
    cell_id: str
    total: int
    by_operation: dict[str, int]
    by_category: dict[str, int]
    by_decision: dict[str, int]
    blocked: int
    events: tuple[ExecutionFileEvent, ...]

    def to_public_dict(self) -> dict[str, object]:
        return {
            "cell_id": self.cell_id,
            "total": self.total,
            "by_operation": self.by_operation,
            "by_category": self.by_category,
            "by_decision": self.by_decision,
            "blocked": self.blocked,
            "events": [e.to_dict() for e in self.events],
        }


def _tally(values: list[str]) -> dict[str, int]:
    out: dict[str, int] = {}
    for value in values:
        out[value] = out.get(value, 0) + 1
    return out


def build_filesystem_report(repo_root: Path, cell_id: str) -> FilesystemReport:
    events = load_file_events(repo_root, cell_id)
    return FilesystemReport(
        cell_id=cell_id,
        total=len(events),
        by_operation=_tally([e.operation for e in events]),
        by_category=_tally([e.path_category for e in events]),
        by_decision=_tally([e.decision for e in events]),
        blocked=sum(1 for e in events if e.decision == "block"),
        events=tuple(events),
    )


def filesystem_diff(repo_root: Path, cell_id: str) -> dict[str, object]:
    """Summarize workspace changes (writes/deletes/renames) by category — no raw paths."""
    events = load_file_events(repo_root, cell_id)
    mutating = [e for e in events if e.operation in ("write", "delete", "rename", "chmod")]
    return {
        "cell_id": cell_id,
        "changed": len(mutating),
        "by_category": _tally([e.path_category for e in mutating]),
        "approval_required": sum(1 for e in mutating if e.decision == "require_approval"),
        "blocked": sum(1 for e in mutating if e.decision == "block"),
    }


def explain_file_event(repo_root: Path, cell_id: str, event_id: str) -> str | None:
    for event in load_file_events(repo_root, cell_id):
        if event.event_id == event_id:
            codes = ", ".join(event.reason_codes) or "none"
            return (
                f"File event {event.event_id}: {event.operation} on a "
                f"'{event.path_category}' path -> {event.decision} "
                f"(reasons: {codes}). Path is referenced by hash only for privacy."
            )
    return None
