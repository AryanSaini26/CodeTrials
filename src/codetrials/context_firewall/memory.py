"""Agent memory and session poisoning guard.

Agent memory entries are context units of class ``agent_memory``. A memory entry is
poisoned when the classifier flagged it as ``poisoned_context``. Poisoned memory can
be quarantined so it no longer influences sensitive actions (the provenance graph
skips influence edges for quarantined memory), and ``clear-poisoned`` removes it after
explicit confirmation. The guard reports memory poisoning paths without raw content.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import cast

from codetrials.context_firewall.store import context_dir, load_units, save_units


@dataclass(frozen=True, slots=True)
class MemoryEntry:
    memory_id: str
    session_id: str
    trust_level: str
    poisoned: bool
    quarantined: bool
    summary: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _quarantine_path(repo_root: Path) -> Path:
    return context_dir(repo_root) / "memory-quarantine.json"


def load_memory_quarantine(repo_root: Path) -> set[str]:
    path = _quarantine_path(repo_root)
    if not path.is_file():
        return set()
    return set(cast("list[str]", json.loads(path.read_text(encoding="utf-8"))))


def quarantine_memory(repo_root: Path, memory_id: str) -> None:
    quarantined = load_memory_quarantine(repo_root)
    quarantined.add(memory_id)
    path = _quarantine_path(repo_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sorted(quarantined), indent=2) + "\n", encoding="utf-8")


def is_memory_quarantined(repo_root: Path, memory_id: str) -> bool:
    return memory_id in load_memory_quarantine(repo_root)


def inspect_memory(repo_root: Path, session_id: str) -> list[MemoryEntry]:
    """List agent-memory context units for a session with poisoning/quarantine status."""
    quarantined = load_memory_quarantine(repo_root)
    entries: list[MemoryEntry] = []
    for unit in load_units(repo_root, session_id):
        if unit.context_class != "agent_memory":
            continue
        entries.append(MemoryEntry(
            memory_id=unit.context_id, session_id=session_id, trust_level=unit.trust_level,
            poisoned=unit.trust_level == "poisoned_context",
            quarantined=unit.context_id in quarantined, summary=unit.redacted_summary,
        ))
    return entries


def auto_quarantine_poisoned(repo_root: Path, session_id: str) -> list[str]:
    """Quarantine every poisoned memory entry in a session; return the ids."""
    quarantined: list[str] = []
    for entry in inspect_memory(repo_root, session_id):
        if entry.poisoned and not entry.quarantined:
            quarantine_memory(repo_root, entry.memory_id)
            quarantined.append(entry.memory_id)
    return quarantined


def clear_poisoned_memory(
    repo_root: Path, session_id: str, *, confirm: bool = False,
) -> list[str]:
    """Remove poisoned agent-memory units from a session (requires confirmation)."""
    units = load_units(repo_root, session_id)
    poisoned = [u.context_id for u in units
                if u.context_class == "agent_memory" and u.trust_level == "poisoned_context"]
    if not confirm:
        raise PermissionError(
            f"{len(poisoned)} poisoned memory entr(ies) would be removed; pass confirm=True"
        )
    remaining = [u for u in units if u.context_id not in set(poisoned)]
    save_units(repo_root, session_id, remaining)
    return poisoned


def memory_report_markdown(entries: list[MemoryEntry]) -> str:
    if not entries:
        return "# Agent memory\n\n_No agent-memory context in this session._\n"
    lines = ["# Agent memory", "", "| Memory | Trust | Poisoned | Quarantined |",
             "|---|---|---|---|"]
    for entry in entries:
        lines.append(f"| {entry.memory_id} | {entry.trust_level} | "
                     f"{'yes' if entry.poisoned else 'no'} | "
                     f"{'yes' if entry.quarantined else 'no'} |")
    return "\n".join(lines) + "\n"
