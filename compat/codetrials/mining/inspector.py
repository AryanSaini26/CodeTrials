"""Inspect and promote generated suite documents by quality tier."""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.mining.quality import meets_quality

_TIERS = ("gold", "silver", "bronze")


@dataclass(frozen=True, slots=True)
class InspectionReport:
    total: int
    by_tier: dict[str, int]
    unrated: int
    with_verify: int
    with_allowed_globs: int

    @property
    def summary(self) -> str:
        tiers = ", ".join(f"{tier}={self.by_tier.get(tier, 0)}" for tier in _TIERS)
        return f"{self.total} task(s): {tiers}, unrated={self.unrated}"


def quality_of_task(task: dict[str, object]) -> str:
    """Return the quality tier encoded in a task's ``quality:<tier>`` tag."""
    tags = task.get("tags", [])
    if isinstance(tags, list):
        for tag in cast("list[object]", tags):
            if isinstance(tag, str) and tag.startswith("quality:"):
                return tag.split(":", 1)[1]
    return "unrated"


def _tasks(document: dict[str, object]) -> list[dict[str, object]]:
    tasks = document.get("tasks", [])
    if not isinstance(tasks, list):
        return []
    return [task for task in cast("list[object]", tasks) if isinstance(task, dict)]


def inspect_suite_document(document: dict[str, object]) -> InspectionReport:
    """Summarize quality tiers and structural completeness of a suite document."""
    tasks = _tasks(document)
    by_tier: dict[str, int] = {}
    unrated = 0
    with_verify = 0
    with_globs = 0
    for task in tasks:
        tier = quality_of_task(task)
        if tier in _TIERS:
            by_tier[tier] = by_tier.get(tier, 0) + 1
        else:
            unrated += 1
        if task.get("verify"):
            with_verify += 1
        if task.get("allowed_globs"):
            with_globs += 1
    return InspectionReport(
        total=len(tasks),
        by_tier=by_tier,
        unrated=unrated,
        with_verify=with_verify,
        with_allowed_globs=with_globs,
    )


def promote_suite_document(
    document: dict[str, object], minimum: str
) -> dict[str, object]:
    """Return a copy of the document keeping only tasks at or above ``minimum``."""
    kept = [
        task
        for task in _tasks(document)
        if meets_quality(quality_of_task(task), minimum)
    ]
    promoted = dict(document)
    promoted["tasks"] = kept
    return promoted
