"""Fundraising milestone tracker — turn 'get funding' into measurable gates."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import cast

MILESTONE_STATES = ("todo", "in_progress", "done")

# category -> milestone keys
_MILESTONES: dict[str, tuple[str, ...]] = {
    "technical": (
        "runtime-demo-works",
        "control-plane-demo-works",
        "github-required-check-works",
        "ai-sbom-works",
        "ciso-report-works",
    ),
    "market": (
        "public-benchmark-published",
        "3-design-partner-calls",
        "1-paid-pilot-or-loi",
        "10-github-stars",
        "100-github-stars",
        "5-serious-inbound-leads",
    ),
    "revenue": (
        "first-paid-report",
        "first-monthly-subscription",
        "first-self-hosted-pilot",
    ),
    "fundraising": (
        "pitch-deck-drafted",
        "data-room-ready",
        "warm-intros-list",
        "yc-application-draft",
        "pre-seed-target-list",
    ),
}

# Defaults that are demonstrably true from this repository's own capabilities.
_DEFAULT_DONE = frozenset(
    {
        "runtime-demo-works",
        "control-plane-demo-works",
        "github-required-check-works",
        "ai-sbom-works",
        "ciso-report-works",
    }
)


@dataclass(frozen=True, slots=True)
class Milestone:
    category: str
    key: str
    status: str

    @property
    def next_action(self) -> str:
        if self.status == "done":
            return "Done."
        return _NEXT_ACTIONS.get(self.key, "Make progress and update the status.")


_NEXT_ACTIONS = {
    "public-benchmark-published": "Run `codetrials trust-index publish <edition>`.",
    "3-design-partner-calls": "Book design-partner calls; log leads.",
    "1-paid-pilot-or-loi": "Convert a pilot (`codetrials pilot ...`).",
    "10-github-stars": "Share the repo and demos.",
    "100-github-stars": "Publish the Trust Index and a launch post.",
    "first-paid-report": "Deliver a paid private report.",
    "pitch-deck-drafted": "Draft the deck from the funding proof pack.",
    "data-room-ready": "Run `codetrials company data-room`.",
}


def _path(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "fundraising.json"


def _load_overrides(repo_root: Path) -> dict[str, str]:
    path = _path(repo_root)
    if not path.is_file():
        return {}
    try:
        raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    except (json.JSONDecodeError, OSError):
        return {}
    return {str(k): str(v) for k, v in raw.items()}


def list_milestones(repo_root: Path) -> list[Milestone]:
    overrides = _load_overrides(repo_root)
    out: list[Milestone] = []
    for category, keys in _MILESTONES.items():
        for key in keys:
            status = overrides.get(key, "done" if key in _DEFAULT_DONE else "todo")
            out.append(Milestone(category=category, key=key, status=status))
    return out


def update_milestone(repo_root: Path, key: str, status: str) -> Milestone:
    if status not in MILESTONE_STATES:
        raise ValueError(f"status must be one of {MILESTONE_STATES}")
    known = {k for keys in _MILESTONES.values() for k in keys}
    if key not in known:
        raise ValueError(f"unknown milestone {key!r}")
    overrides = _load_overrides(repo_root)
    overrides[key] = status
    path = _path(repo_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(overrides, indent=2) + "\n", encoding="utf-8")
    category = next(cat for cat, keys in _MILESTONES.items() if key in keys)
    return Milestone(category=category, key=key, status=status)


def fundraising_status(repo_root: Path) -> dict[str, object]:
    milestones = list_milestones(repo_root)
    done = sum(1 for m in milestones if m.status == "done")
    return {
        "total": len(milestones),
        "done": done,
        "in_progress": sum(1 for m in milestones if m.status == "in_progress"),
        "todo": sum(1 for m in milestones if m.status == "todo"),
        "progress": round(done / len(milestones), 4) if milestones else 0.0,
    }


def fundraising_status_markdown(repo_root: Path) -> str:
    status = fundraising_status(repo_root)
    lines = [
        "# Fundraising status",
        "",
        f"Progress: {status['done']}/{status['total']} milestones done "
        f"({float(cast('float', status['progress'])):.0%}).",
        "",
        "| Category | Milestone | Status | Next action |",
        "| --- | --- | --- | --- |",
    ]
    for milestone in list_milestones(repo_root):
        lines.append(
            f"| {milestone.category} | {milestone.key} | {milestone.status} | "
            f"{milestone.next_action} |"
        )
    lines.append("")
    return "\n".join(lines) + "\n"
