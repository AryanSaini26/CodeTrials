import sqlite3
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import pytest

from codetrials.db import RunRepository, connect_database, initialize_database
from codetrials.db.models import RuntimeActionRecord, RuntimeDecisionRecord, SuiteRunRecord
from codetrials.runtime import create_runtime_session_record, utc_now
from codetrials.runtime.staging import stage_file_write


def _suite_record(root: Path) -> SuiteRunRecord:
    return SuiteRunRecord(
        id="suite-test",
        suite_name="test-suite",
        suite_path="suite.yaml",
        repo_root=str(root),
        base_commit="abc",
        started_at="2026-06-22T22:00:00+00:00",
        finished_at=None,
        status="running",
        total_runs=0,
        passed_runs=0,
        failed_runs=0,
        blocked_runs=0,
        error_runs=0,
        average_score=0,
        artifact_directory=str(root / ".codetrials/runs/suite-test"),
        report_json_path=None,
        report_html_path=None,
    )


def test_initializes_schema_idempotently(tmp_path: Path) -> None:
    first = initialize_database(tmp_path)
    second = initialize_database(tmp_path)

    assert first == second
    assert first.exists()
    with connect_database(first) as connection:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        version = connection.execute("PRAGMA user_version").fetchone()[0]

    assert version == 4
    assert {
        "suite_runs",
        "agent_runs",
        "verification_results",
        "diff_summaries",
        "changed_files",
        "risk_findings",
        "runtime_sessions",
        "runtime_actions",
        "runtime_decisions",
        "runtime_staged_actions",
    } <= tables


def test_wal_setup_retries_a_busy_first_open(tmp_path: Path) -> None:
    database = tmp_path / "history.db"
    with closing(sqlite3.connect(database)) as writer:
        writer.execute("BEGIN EXCLUSIVE")

        def release(_: float) -> None:
            writer.rollback()

        # Release the competing lock on the first retry without a timing race.
        with patch("codetrials.db.connection.sleep", side_effect=release) as pause:
            with closing(connect_database(database)) as db:
                assert db.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
                assert db.execute("PRAGMA busy_timeout").fetchone()[0] == 5000
            pause.assert_called_once()


def test_wal_setup_stops_when_lock_persists(tmp_path: Path) -> None:
    database = tmp_path / "history.db"
    with closing(sqlite3.connect(database)) as writer:
        writer.execute("BEGIN EXCLUSIVE")
        with (
            patch("codetrials.db.connection.monotonic", side_effect=[0.0, 5.0]),
            pytest.raises(sqlite3.OperationalError) as caught,
        ):
            connect_database(database)
        assert caught.value.sqlite_errorcode == sqlite3.SQLITE_BUSY


def test_inserts_updates_and_queries_suite_runs(tmp_path: Path) -> None:
    repository = RunRepository(tmp_path)
    record = _suite_record(tmp_path)
    repository.insert_suite_run(record)

    assert repository.get_latest_suite_run() == record
    assert repository.get_suite_run(record.id) == record
    assert repository.list_suite_runs() == (record,)

    finished = replace(
        record, status="passed", finished_at="2026-06-22T22:01:00+00:00"
    )
    repository.update_suite_run(finished)
    assert repository.get_suite_run(record.id) == finished


def test_migrates_v1_database_with_empty_task_tags(tmp_path: Path) -> None:
    database = tmp_path / ".codetrials" / "codetrials.db"
    database.parent.mkdir(parents=True)
    with sqlite3.connect(database) as connection:
        connection.execute("CREATE TABLE agent_runs (id TEXT PRIMARY KEY)")
        connection.execute("PRAGMA user_version = 1")

    initialize_database(tmp_path)

    with connect_database(database) as connection:
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        columns = {
            row[1]: row[4]
            for row in connection.execute("PRAGMA table_info(agent_runs)").fetchall()
        }
    assert version == 4
    assert columns["task_tags_json"] == "'[]'"


def test_persists_runtime_sessions_actions_and_decisions(tmp_path: Path) -> None:
    repository = RunRepository(tmp_path)
    session = create_runtime_session_record(
        agent_name="claude-code",
        raw_intent="Fix auth bug without changing CI",
        repo_id="repo",
    )
    repository.insert_runtime_session(session)
    action = RuntimeActionRecord(
        id="action-1",
        session_id=session.id,
        sequence_number=1,
        action_type="write_file",
        proposed_payload_json='{"path":"src/auth/session.py"}',
        normalized_payload_json='{"path":"src/auth/session.py","category":"auth"}',
        risk_score=0.2,
        status="proposed",
        created_at=utc_now(),
    )
    decision = RuntimeDecisionRecord(
        id="decision-1",
        action_id=action.id,
        decision="allow",
        reason_code="intent.auth.in_scope",
        policy_rules_json='["allow-auth"]',
        explanation="Auth file is in scope for auth intent.",
        created_at=utc_now(),
    )

    repository.insert_runtime_action(action)
    repository.insert_runtime_decision(decision)

    assert repository.get_runtime_session(session.id) == session
    assert repository.get_latest_runtime_session() == session
    assert repository.list_runtime_sessions() == (session,)
    timeline = repository.list_runtime_actions(session.id)
    assert timeline[0].action == action
    assert timeline[0].decisions == (decision,)
    assert repository.close_runtime_session(session.id) == 1
    closed = repository.get_runtime_session(session.id)
    assert closed is not None
    assert closed.status == "closed"
    assert closed.closed_at is not None


def test_persists_runtime_staged_actions(tmp_path: Path) -> None:
    repository = RunRepository(tmp_path)
    session = create_runtime_session_record(
        agent_name="codex",
        raw_intent="Fix docs",
        repo_id="repo",
    )
    repository.insert_runtime_session(session)

    record = stage_file_write(
        repository,
        session_id=session.id,
        file_path="README.md",
        content="hello\n",
    )

    assert repository.get_runtime_staged_action(record.id) == record
    assert repository.list_runtime_staged_actions(session.id) == (record,)
    assert repository.update_runtime_staged_action_status(record.id, "approved") == 1
    approved = repository.get_runtime_staged_action(record.id)
    assert approved is not None
    assert approved.status == "approved"
    assert approved.resolved_at is not None
