"""Transactional persistence and queries for run history."""

from __future__ import annotations

import sqlite3
from dataclasses import asdict
from pathlib import Path
from typing import Any

from codetrials.db.connection import connect_database, initialize_database
from codetrials.db.models import AgentRunRecord, SuiteRunRecord


class RunRepository:
    def __init__(self, repo_root: Path) -> None:
        self.repo_root = repo_root.resolve()
        self.database_path = initialize_database(self.repo_root)

    def connect(self) -> sqlite3.Connection:
        return connect_database(self.database_path)

    def insert_suite_run(self, record: SuiteRunRecord) -> None:
        values = asdict(record)
        columns = ", ".join(values)
        placeholders = ", ".join("?" for _ in values)
        with self.connect() as connection:
            connection.execute(
                f"INSERT INTO suite_runs ({columns}) VALUES ({placeholders})",
                tuple(values.values()),
            )

    def update_suite_run(self, record: SuiteRunRecord) -> None:
        values = asdict(record)
        identifier = values.pop("id")
        assignments = ", ".join(f"{column} = ?" for column in values)
        with self.connect() as connection:
            connection.execute(
                f"UPDATE suite_runs SET {assignments} WHERE id = ?",
                (*values.values(), identifier),
            )

    def get_latest_suite_run(self) -> SuiteRunRecord | None:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT * FROM suite_runs ORDER BY started_at DESC, id DESC LIMIT 1"
            ).fetchone()
        return _suite_record(row)

    def get_suite_run(self, run_id: str) -> SuiteRunRecord | None:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT * FROM suite_runs WHERE id = ?", (run_id,)
            ).fetchone()
        return _suite_record(row)

    def list_suite_runs(self, limit: int = 20) -> tuple[SuiteRunRecord, ...]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM suite_runs ORDER BY started_at DESC, id DESC LIMIT ?", (limit,)
            ).fetchall()
        return tuple(_suite_record_required(row) for row in rows)


def _suite_record(row: sqlite3.Row | None) -> SuiteRunRecord | None:
    return None if row is None else _suite_record_required(row)


def _suite_record_required(row: sqlite3.Row) -> SuiteRunRecord:
    values: dict[str, Any] = dict(row)
    return SuiteRunRecord(**values)


def agent_record_from_row(row: sqlite3.Row) -> AgentRunRecord:
    values: dict[str, Any] = dict(row)
    values["cost_available"] = bool(values["cost_available"])
    return AgentRunRecord(**values)
