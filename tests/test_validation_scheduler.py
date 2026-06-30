"""Tests for the continuous validation scheduler (Phase 23)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

from codetrials.appsec_twin.auth import infer_auth_model
from codetrials.appsec_twin.store import init_layout as twin_init
from codetrials.appsec_twin.store import save_latest
from codetrials.validation.scheduler import (
    CADENCES,
    advance,
    create_schedule,
    is_due,
    recommended_trigger,
    run_due,
    schedule_from_dict,
)
from codetrials.validation.store import init_layout, save_record

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "appsec"


def test_schedule_created() -> None:
    schedule = create_schedule("idor", "daily")
    assert schedule.schedule_id.startswith("ctsched_")
    assert schedule.cadence == "daily"
    assert is_due(schedule)  # new schedules are immediately due


def test_advance_moves_next_due() -> None:
    schedule = create_schedule("idor", "daily")
    advanced = advance(schedule)
    assert not is_due(advanced)


def test_due_check() -> None:
    schedule = create_schedule("idor", "weekly")
    future = datetime.now(UTC) + timedelta(weeks=2)
    assert is_due(advance(schedule), at=future)


def test_recommended_trigger() -> None:
    assert recommended_trigger("auth") == "auth_change"
    assert recommended_trigger("dependency") == "dependency_change"
    assert recommended_trigger("unknown") == "scheduled"


def test_run_due(tmp_path: Path) -> None:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    twin_init(tmp_path)
    save_latest(tmp_path, "auth-model.json", infer_auth_model(_FIX / "fastapi-app").to_dict())
    init_layout(tmp_path)
    schedule = create_schedule("idor", "daily")
    save_record(tmp_path, "schedules", schedule.schedule_id, schedule.to_dict())
    run_ids = run_due(tmp_path)
    assert len(run_ids) == 1


def test_cadences() -> None:
    assert set(CADENCES) == {"hourly", "daily", "weekly", "on_change"}


def test_roundtrip() -> None:
    schedule = create_schedule("sqli", "weekly", "dependency_change")
    assert schedule_from_dict(schedule.to_dict()).to_dict() == schedule.to_dict()
