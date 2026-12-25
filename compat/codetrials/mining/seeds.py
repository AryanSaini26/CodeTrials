"""Task seeds mined from changelogs and issue trackers.

Unlike commit-derived tasks, seeds have no reference solution, so they cannot be
auto-verified. They are *prompt starting points* a maintainer can flesh out into
real tasks. Parsing is offline and deterministic.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import cast

_BULLET = re.compile(r"^\s*[-*+]\s+(.*\S)\s*$")
_VERSION_HEADING = re.compile(r"^#{1,3}\s*\[?v?(\d+\.\d+[^\]\s]*)")
_KEYWORD_TAGS: tuple[tuple[str, str], ...] = (
    ("fix", "bugfix"),
    ("bug", "bugfix"),
    ("regress", "regression"),
    ("secur", "security"),
    ("perf", "performance"),
    ("refactor", "refactor"),
    ("add", "feature"),
    ("feature", "feature"),
)


@dataclass(frozen=True, slots=True)
class TaskSeed:
    """A prospective task drawn from a non-commit source."""

    title: str
    source: str
    reference: str | None
    tags: tuple[str, ...]


def classify_tags(text: str) -> tuple[str, ...]:
    lowered = text.lower()
    tags: list[str] = []
    for keyword, tag in _KEYWORD_TAGS:
        if keyword in lowered and tag not in tags:
            tags.append(tag)
    return tuple(tags)


def seeds_from_changelog(path: Path, *, limit: int = 50) -> tuple[TaskSeed, ...]:
    """Extract bullet entries from a Keep-a-Changelog style file."""
    text = path.read_text(encoding="utf-8", errors="replace")
    seeds: list[TaskSeed] = []
    current_version: str | None = None
    for line in text.splitlines():
        heading = _VERSION_HEADING.match(line)
        if heading is not None:
            current_version = heading.group(1)
            continue
        bullet = _BULLET.match(line)
        if bullet is None:
            continue
        title = bullet.group(1).strip()
        if not title:
            continue
        reference = f"changelog:{current_version}" if current_version else "changelog"
        seeds.append(
            TaskSeed(
                title=title,
                source="changelog",
                reference=reference,
                tags=classify_tags(title),
            )
        )
        if len(seeds) >= limit:
            break
    return tuple(seeds)


def seeds_from_issues(path: Path, *, limit: int = 50) -> tuple[TaskSeed, ...]:
    """Extract task seeds from a JSON issue export.

    Accepts a list of issue objects (GitHub-style ``title``/``number``/``labels``
    or ``state``) or an object with an ``issues`` list.
    """
    raw: object = json.loads(path.read_text(encoding="utf-8"))
    issues: object = (
        cast("dict[str, object]", raw).get("issues", []) if isinstance(raw, dict) else raw
    )
    seeds: list[TaskSeed] = []
    if not isinstance(issues, list):
        return ()
    for entry in cast("list[object]", issues):
        if not isinstance(entry, dict):
            continue
        item = cast("dict[str, object]", entry)
        if str(item.get("state", "open")).lower() == "closed":
            continue
        title = str(item.get("title", "")).strip()
        if not title:
            continue
        number = item.get("number")
        reference = f"issue:#{number}" if number is not None else "issue"
        labels = _labels(item.get("labels"))
        tags = tuple(dict.fromkeys((*classify_tags(title), *labels)))
        seeds.append(
            TaskSeed(title=title, source="issue", reference=reference, tags=tags)
        )
        if len(seeds) >= limit:
            break
    return tuple(seeds)


def _labels(value: object) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    labels: list[str] = []
    for label in cast("list[object]", value):
        if isinstance(label, str):
            labels.append(label)
        elif isinstance(label, dict):
            name = cast("dict[str, object]", label).get("name")
            if isinstance(name, str):
                labels.append(name)
    return tuple(labels)
