from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from codetrials.collaboration import CollaborationError, CollaborationStore


def test_assign_and_list(tmp_path: Path) -> None:
    store = CollaborationStore(tmp_path)
    store.assign("run1:secret_detected", "alice@example.com")
    assignments = store.list_assignments()
    assert len(assignments) == 1
    assert assignments[0].assignee == "alice@example.com"


def test_assign_requires_assignee(tmp_path: Path) -> None:
    with pytest.raises(CollaborationError):
        CollaborationStore(tmp_path).assign("f1", "")


def test_comment(tmp_path: Path) -> None:
    store = CollaborationStore(tmp_path)
    store.comment("f1", "bob", "looks risky")
    store.comment("f1", "ana", "agreed")
    assert len(store.list_comments("f1")) == 2
    with pytest.raises(CollaborationError):
        store.comment("f1", "bob", "   ")


def test_accept_risk_requires_reason_and_expiry(tmp_path: Path) -> None:
    store = CollaborationStore(tmp_path)
    with pytest.raises(CollaborationError):
        store.accept_risk("f1", "", "2026-12-31")
    with pytest.raises(CollaborationError):
        store.accept_risk("f1", "ok", "not-a-date")
    accepted = store.accept_risk("f1", "accepted by lead", "2026-12-31", "lead")
    assert accepted.reason == "accepted by lead"
    assert accepted.is_expired(date(2026, 1, 1)) is False
    assert accepted.is_expired(date(2027, 1, 1)) is True


def test_exceptions_expire(tmp_path: Path) -> None:
    store = CollaborationStore(tmp_path)
    store.add_exception("ci_workflow_change", "known migration", "2026-12-31", "lead")
    exceptions = store.list_exceptions()
    assert len(exceptions) == 1
    assert exceptions[0].is_expired(date(2027, 6, 1)) is True
    with pytest.raises(CollaborationError):
        store.add_exception("x", "", "2026-12-31")


def test_accepted_risk_in_audit_export(tmp_path: Path) -> None:
    from dataclasses import replace

    from codetrials.compliance import build_audit_record
    from codetrials.db import RunRepository
    from codetrials.db.models import SuiteRunRecord
    from tests.test_report import sample_result

    history = RunRepository(tmp_path)
    history.insert_suite_run(
        SuiteRunRecord(
            id="suite-x", suite_name="Bench", suite_path="s.yaml", repo_root=str(tmp_path),
            base_commit="abc", started_at="s", finished_at="f", status="passed",
            total_runs=0, passed_runs=0, failed_runs=0, blocked_runs=0, error_runs=0,
            average_score=0, artifact_directory=str(tmp_path / "runs"), report_json_path=None,
            report_html_path=None,
        )
    )
    history.insert_agent_run("suite-x", replace(sample_result(), suite_run_id="suite-x"))
    CollaborationStore(tmp_path).accept_risk("run:cat", "accepted", "2026-12-31", "lead")
    record = build_audit_record(history, "suite-x").record
    accepted = record["accepted_risks"]
    assert isinstance(accepted, list)
    assert accepted[0]["finding_id"] == "run:cat"
