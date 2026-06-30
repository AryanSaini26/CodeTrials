"""Continuous validation scheduler.

Schedules validation campaigns to run on a cadence or after relevant changes (route/auth/
dependency). Schedules are local records; ``run due`` executes the ones whose next-due time
has passed. Reports are public-safe.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import cast

CADENCES = ("hourly", "daily", "weekly", "on_change")
TRIGGERS = (
    "manual", "pr_change", "dependency_change", "auth_change", "route_change",
    "scheduled", "intelligence_advisory",
)

_CADENCE_DELTA = {
    "hourly": timedelta(hours=1),
    "daily": timedelta(days=1),
    "weekly": timedelta(weeks=1),
    "on_change": timedelta(days=0),
}


@dataclass(frozen=True, slots=True)
class Schedule:
    schedule_id: str
    campaign_category: str
    cadence: str
    trigger: str
    created_at: str
    next_due: str

    def to_dict(self) -> dict[str, object]:
        return {
            "schedule_id": self.schedule_id, "campaign_category": self.campaign_category,
            "cadence": self.cadence, "trigger": self.trigger,
            "created_at": self.created_at, "next_due": self.next_due,
        }


def _now() -> datetime:
    return datetime.now(UTC)


def create_schedule(category: str, cadence: str, trigger: str = "scheduled") -> Schedule:
    if cadence not in CADENCES:
        cadence = "daily"
    if trigger not in TRIGGERS:
        trigger = "scheduled"
    now = _now()
    seed = f"{category}:{cadence}:{trigger}"
    return Schedule(
        schedule_id=f"ctsched_{hashlib.sha256(seed.encode()).hexdigest()[:10]}",
        campaign_category=category, cadence=cadence, trigger=trigger,
        created_at=now.isoformat(), next_due=now.isoformat(),
    )


def schedule_from_dict(item: dict[str, object]) -> Schedule:
    return Schedule(
        schedule_id=str(item["schedule_id"]),
        campaign_category=str(item.get("campaign_category", "broken_access_control")),
        cadence=str(item.get("cadence", "daily")), trigger=str(item.get("trigger", "scheduled")),
        created_at=str(item.get("created_at", "")), next_due=str(item.get("next_due", "")),
    )


def is_due(schedule: Schedule, *, at: datetime | None = None) -> bool:
    at = at or _now()
    try:
        due = datetime.fromisoformat(schedule.next_due)
    except ValueError:  # pragma: no cover - defensive
        return True
    return at >= due


def advance(schedule: Schedule) -> Schedule:
    from dataclasses import replace

    delta = _CADENCE_DELTA.get(schedule.cadence, timedelta(days=1))
    return replace(schedule, next_due=(_now() + delta).isoformat())


def recommended_trigger(change_kind: str) -> str:
    return {
        "route": "route_change", "auth": "auth_change", "dependency": "dependency_change",
        "pr": "pr_change",
    }.get(change_kind, "scheduled")


def run_due(repo_root: Path) -> list[str]:
    """Run all due schedules' campaigns; return the run ids produced."""
    from codetrials.validation.category_run import run_category
    from codetrials.validation.store import list_records, save_record

    run_ids: list[str] = []
    for record in list_records(repo_root, "schedules"):
        if not isinstance(record, dict):
            continue
        schedule = schedule_from_dict(cast("dict[str, object]", record))
        if not is_due(schedule):
            continue
        result = run_category(repo_root, schedule.campaign_category)
        run_ids.append(result.run_id)
        save_record(repo_root, "schedules", schedule.schedule_id, advance(schedule).to_dict())
    return run_ids


def schedule_report_html(schedules: list[Schedule]) -> str:
    rows = "".join(
        f"<tr><td>{s.schedule_id}</td><td>{s.campaign_category}</td>"
        f"<td>{s.cadence}</td><td>{s.trigger}</td><td>{s.next_due}</td></tr>"
        for s in schedules
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Validation schedule</title></head><body>"
        "<h1>CodeTrials validation schedule</h1>"
        "<table border='1' cellpadding='6'><tr><th>Schedule</th><th>Category</th>"
        f"<th>Cadence</th><th>Trigger</th><th>Next due</th></tr>{rows}</table>"
        "</body></html>\n"
    )
