import sqlite3
from dataclasses import replace
from pathlib import Path

from codetrials.db import RunRepository, connect_database, initialize_database
from codetrials.db.models import SuiteRunRecord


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

    assert version == 2
    assert {
        "suite_runs",
        "agent_runs",
        "verification_results",
        "diff_summaries",
        "changed_files",
        "risk_findings",
    } <= tables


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
    assert version == 2
    assert columns["task_tags_json"] == "'[]'"
