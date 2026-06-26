"""Build an org-wide agent inventory from discovered activities."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import cast

from codetrials.control_plane.discovery import AgentActivity


def _empty_strs() -> list[str]:
    return []


@dataclass(frozen=True, slots=True)
class AgentInventoryEntry:
    agent_id: str
    agent_name: str
    vendor: str | None
    source_systems: list[str] = field(default_factory=_empty_strs)
    repos_seen: list[str] = field(default_factory=_empty_strs)
    first_seen: str = ""
    last_seen: str = ""
    activity_count: int = 0
    pr_count: int = 0
    commit_count: int = 0
    confidence: float = 0.0


def build_inventory(activities: list[AgentActivity]) -> list[AgentInventoryEntry]:
    grouped: dict[str, list[AgentActivity]] = {}
    for activity in activities:
        key = activity.agent_name or "unknown_agent"
        grouped.setdefault(key, []).append(activity)

    entries: list[AgentInventoryEntry] = []
    for name, group in grouped.items():
        sources = sorted({a.source for a in group})
        repos = sorted({a.repo_full_name for a in group if a.repo_full_name})
        dates = sorted(a.created_at for a in group if a.created_at)
        vendor = next((a.agent_vendor for a in group if a.agent_vendor), None)
        entries.append(
            AgentInventoryEntry(
                agent_id=f"agent-{name}",
                agent_name=name,
                vendor=vendor,
                source_systems=sources,
                repos_seen=repos,
                first_seen=dates[0] if dates else "",
                last_seen=dates[-1] if dates else "",
                activity_count=len(group),
                pr_count=sum(1 for a in group if a.activity_type == "pull_request"),
                commit_count=sum(1 for a in group if a.activity_type == "commit"),
                confidence=round(max(a.confidence for a in group), 4),
            )
        )
    entries.sort(key=lambda e: (-e.activity_count, e.agent_name))
    return entries


def inventory_path(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "agent-inventory.json"


def save_inventory(repo_root: Path, entries: list[AgentInventoryEntry]) -> Path:
    path = inventory_path(repo_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps([asdict(e) for e in entries], indent=2) + "\n", encoding="utf-8"
    )
    return path


def load_inventory(repo_root: Path) -> list[AgentInventoryEntry]:
    path = inventory_path(repo_root)
    if not path.is_file():
        return []
    raw = cast("list[object]", json.loads(path.read_text(encoding="utf-8")))
    entries: list[AgentInventoryEntry] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        d = cast("dict[str, object]", item)
        entries.append(
            AgentInventoryEntry(
                agent_id=str(d["agent_id"]),
                agent_name=str(d["agent_name"]),
                vendor=cast("str | None", d.get("vendor")),
                source_systems=[str(s) for s in cast("list[object]", d.get("source_systems", []))],
                repos_seen=[str(s) for s in cast("list[object]", d.get("repos_seen", []))],
                first_seen=str(d.get("first_seen", "")),
                last_seen=str(d.get("last_seen", "")),
                activity_count=int(cast("int", d.get("activity_count", 0))),
                pr_count=int(cast("int", d.get("pr_count", 0))),
                commit_count=int(cast("int", d.get("commit_count", 0))),
                confidence=float(cast("float", d.get("confidence", 0.0))),
            )
        )
    return entries


def inventory_report_markdown(entries: list[AgentInventoryEntry]) -> str:
    lines = [
        "# Org-wide agent inventory",
        "",
        f"{len(entries)} agent identity(ies) seen across discovered activity.",
        "",
        "| Agent | Vendor | Sources | Repos | Activities | PRs | Commits | Confidence |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for entry in entries:
        lines.append(
            f"| {entry.agent_name} | {entry.vendor or '-'} | "
            f"{', '.join(entry.source_systems) or '-'} | {len(entry.repos_seen)} | "
            f"{entry.activity_count} | {entry.pr_count} | {entry.commit_count} | "
            f"{entry.confidence:.2f} |"
        )
    if not entries:
        lines.append("| (none) | - | - | 0 | 0 | 0 | 0 | 0.00 |")
    lines += [
        "",
        "Unknown agents are listed as `unknown_agent` rather than ignored.",
        "",
    ]
    return "\n".join(lines) + "\n"
