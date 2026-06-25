from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from codetrials.usage import UsageError, UsageStore


def test_record_and_recent(tmp_path: Path) -> None:
    store = UsageStore(tmp_path)
    store.record("report_uploaded")
    store.record("agent_run_recorded", quantity=4)
    events = store.recent()
    assert len(events) == 2
    assert {e.event_type for e in events} == {"report_uploaded", "agent_run_recorded"}


def test_unknown_event_rejected(tmp_path: Path) -> None:
    with pytest.raises(UsageError):
        UsageStore(tmp_path).record("mystery_event")


def test_forbidden_metadata_rejected(tmp_path: Path) -> None:
    store = UsageStore(tmp_path)
    with pytest.raises(UsageError):
        store.record("policy_check_run", metadata={"diff": "evil"})


def test_monthly_summary(tmp_path: Path) -> None:
    store = UsageStore(tmp_path)
    store.record("agent_run_recorded", quantity=3)
    store.record("agent_run_recorded", quantity=2)
    store.record("report_uploaded")
    month = datetime.now(UTC).strftime("%Y-%m")
    summary = store.monthly_summary(month)
    assert summary["agent_run_recorded"] == 5.0
    assert summary["report_uploaded"] == 1.0


def test_monthly_summary_other_month_empty(tmp_path: Path) -> None:
    store = UsageStore(tmp_path)
    store.record("report_uploaded")
    assert store.monthly_summary("1999-01") == {}
