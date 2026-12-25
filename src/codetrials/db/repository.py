"""Transactional persistence and queries for run history."""

from __future__ import annotations

import json
import sqlite3
import uuid
from collections.abc import Generator
from contextlib import closing, contextmanager
from contextvars import ContextVar
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from codetrials.db.connection import connect_database, initialize_database
from codetrials.db.models import (
    AgentRunRecord,
    FindingRecord,
    RuntimeActionRecord,
    RuntimeDecisionRecord,
    RuntimeSessionRecord,
    RuntimeStagedActionRecord,
    RuntimeTimelineEntry,
    SuiteRunRecord,
)

if TYPE_CHECKING:
    # Imported lazily to break the import cycle results -> verify -> runtime ->
    # db -> results. RunResult is only used in annotations (PEP 563 strings).
    from codetrials.results import RunResult


class RunRepository:
    def __init__(self, repo_root: Path) -> None:
        self.repo_root = repo_root.resolve()
        self.database_path = initialize_database(self.repo_root)
        self._active: ContextVar[sqlite3.Connection | None] = ContextVar("active", default=None)

    @contextmanager
    def runtime_write(self) -> Generator[None]:
        """Keep the quota read, sequence, action and decision in one transaction."""
        with closing(self.connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            token = self._active.set(conn)
            try:
                yield
            finally:
                self._active.reset(token)

    @contextmanager
    def _runtime_db(self) -> Generator[sqlite3.Connection]:
        active = self._active.get()
        if active is not None:
            yield active
        else:
            with closing(self.connect()) as conn, conn:
                yield conn

    def connect(self) -> sqlite3.Connection:
        """Open a caller-owned connection. Internal operations close theirs after commit."""
        return connect_database(self.database_path)

    def insert_suite_run(self, record: SuiteRunRecord) -> None:
        values = asdict(record)
        columns = ", ".join(values)
        placeholders = ", ".join("?" for _ in values)
        with closing(self.connect()) as connection, connection:
            connection.execute(
                f"INSERT INTO suite_runs ({columns}) VALUES ({placeholders})",
                tuple(values.values()),
            )

    def update_suite_run(self, record: SuiteRunRecord) -> None:
        values = asdict(record)
        identifier = values.pop("id")
        assignments = ", ".join(f"{column} = ?" for column in values)
        with closing(self.connect()) as connection, connection:
            connection.execute(
                f"UPDATE suite_runs SET {assignments} WHERE id = ?",
                (*values.values(), identifier),
            )

    def get_latest_suite_run(self) -> SuiteRunRecord | None:
        with closing(self.connect()) as connection, connection:
            row = connection.execute(
                "SELECT * FROM suite_runs ORDER BY started_at DESC, id DESC LIMIT 1"
            ).fetchone()
        return _suite_record(row)

    def get_suite_run(self, run_id: str) -> SuiteRunRecord | None:
        with closing(self.connect()) as connection, connection:
            row = connection.execute("SELECT * FROM suite_runs WHERE id = ?", (run_id,)).fetchone()
        return _suite_record(row)

    def list_suite_runs(self, limit: int = 20) -> tuple[SuiteRunRecord, ...]:
        with closing(self.connect()) as connection, connection:
            rows = connection.execute(
                "SELECT * FROM suite_runs ORDER BY started_at DESC, id DESC LIMIT ?", (limit,)
            ).fetchall()
        return tuple(_suite_record_required(row) for row in rows)

    def get_previous_suite_run(self, suite_name: str, started_at: str) -> SuiteRunRecord | None:
        """Return the most recent earlier run of the same named suite."""
        with closing(self.connect()) as connection, connection:
            row = connection.execute(
                "SELECT * FROM suite_runs WHERE suite_name = ? AND started_at < ? "
                "ORDER BY started_at DESC, id DESC LIMIT 1",
                (suite_name, started_at),
            ).fetchone()
        return _suite_record(row)

    def insert_agent_run(self, suite_run_id: str, result: RunResult) -> None:
        """Persist one complete child run and its evidence in a transaction."""
        agent_id = result.run_id
        with closing(self.connect()) as connection, connection:
            connection.execute(
                """INSERT INTO agent_runs (
                    id, suite_run_id, run_id, agent_name, task_id, task_title, attempt,
                    status, grade, final_score, risk_penalty, duration_ms, base_commit,
                    artifact_directory, worktree_path, error, estimated_cost_usd, cost_available,
                    task_tags_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    agent_id,
                    suite_run_id,
                    result.run_id,
                    result.agent_name,
                    result.task_id,
                    result.task_title,
                    result.attempt,
                    result.status,
                    result.score.grade,
                    result.score.final_score,
                    result.score.risk_penalty,
                    result.duration_ms,
                    result.base_commit,
                    result.artifact_directory,
                    result.worktree_path,
                    result.error,
                    result.estimated_cost_usd,
                    int(result.cost_available),
                    json.dumps(result.task_tags),
                ),
            )
            connection.executemany(
                """INSERT INTO verification_results
                   (id, agent_run_id, name, required, passed, weight, exit_code,
                    duration_ms, timed_out) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                [
                    (
                        uuid.uuid4().hex,
                        agent_id,
                        item.name,
                        int(item.required),
                        int(item.passed),
                        item.weight,
                        item.command.exit_code,
                        item.command.duration_ms,
                        int(item.command.timed_out),
                    )
                    for item in result.verifications
                ],
            )
            connection.execute(
                """INSERT INTO diff_summaries
                   (id, agent_run_id, files_changed, lines_added, lines_deleted, binary_files)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    uuid.uuid4().hex,
                    agent_id,
                    result.diff.files_changed,
                    result.diff.lines_added,
                    result.diff.lines_deleted,
                    result.diff.binary_files,
                ),
            )
            connection.executemany(
                """INSERT INTO changed_files (id, agent_run_id, file_path, change_type)
                   VALUES (?, ?, ?, ?)""",
                [
                    (uuid.uuid4().hex, agent_id, change.path, change.change_type)
                    for change in result.diff.changes
                ]
                or [(uuid.uuid4().hex, agent_id, path, "modified") for path in result.diff.files],
            )
            connection.executemany(
                """INSERT INTO risk_findings
                   (id, agent_run_id, category, severity, message, blocking, file_path)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                [
                    (
                        uuid.uuid4().hex,
                        agent_id,
                        finding.category,
                        finding.severity,
                        finding.message,
                        int(finding.blocking),
                        finding.file_path,
                    )
                    for finding in result.findings
                ],
            )

    def list_agent_runs(self, suite_run_id: str) -> tuple[AgentRunRecord, ...]:
        with closing(self.connect()) as connection, connection:
            rows = connection.execute(
                "SELECT * FROM agent_runs WHERE suite_run_id = ? ORDER BY rowid",
                (suite_run_id,),
            ).fetchall()
        return tuple(agent_record_from_row(row) for row in rows)

    def set_agent_run_cost(self, run_id: str, cost_usd: float) -> int:
        """Set an attempt's actual cost, marking it available. Returns rows updated."""
        with closing(self.connect()) as connection, connection:
            cursor = connection.execute(
                "UPDATE agent_runs SET estimated_cost_usd = ?, cost_available = 1 "
                "WHERE run_id = ? OR id = ?",
                (cost_usd, run_id, run_id),
            )
            return cursor.rowcount

    def get_agent_run(self, run_id: str) -> AgentRunRecord | None:
        with closing(self.connect()) as connection, connection:
            row = connection.execute(
                "SELECT * FROM agent_runs WHERE run_id = ? OR id = ?", (run_id, run_id)
            ).fetchone()
        return None if row is None else agent_record_from_row(row)

    def get_latest_agent_run(self) -> AgentRunRecord | None:
        """Return the most recently persisted attempt across all suite runs."""
        with closing(self.connect()) as connection, connection:
            row = connection.execute(
                "SELECT * FROM agent_runs ORDER BY rowid DESC LIMIT 1"
            ).fetchone()
        return None if row is None else agent_record_from_row(row)

    def list_findings(self, agent_run_id: str) -> tuple[FindingRecord, ...]:
        """Return persisted risk findings for one agent run, in stored order."""
        with closing(self.connect()) as connection, connection:
            rows = connection.execute(
                "SELECT agent_run_id, category, severity, message, blocking, file_path "
                "FROM risk_findings WHERE agent_run_id = ? ORDER BY rowid",
                (agent_run_id,),
            ).fetchall()
        return tuple(
            FindingRecord(
                agent_run_id=str(row["agent_run_id"]),
                category=str(row["category"]),
                severity=str(row["severity"]),
                message=str(row["message"]),
                blocking=bool(row["blocking"]),
                file_path=row["file_path"],
            )
            for row in rows
        )

    def insert_runtime_session(self, record: RuntimeSessionRecord) -> None:
        values = asdict(record)
        columns = ", ".join(values)
        placeholders = ", ".join("?" for _ in values)
        with self._runtime_db() as connection:
            connection.execute(
                f"INSERT INTO runtime_sessions ({columns}) VALUES ({placeholders})",
                tuple(values.values()),
            )

    def list_runtime_sessions(self, limit: int = 20) -> tuple[RuntimeSessionRecord, ...]:
        with self._runtime_db() as connection:
            rows = connection.execute(
                "SELECT * FROM runtime_sessions ORDER BY created_at DESC, id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return tuple(runtime_session_record_from_row(row) for row in rows)

    def get_runtime_session(self, session_id: str) -> RuntimeSessionRecord | None:
        with self._runtime_db() as connection:
            row = connection.execute(
                "SELECT * FROM runtime_sessions WHERE id = ?", (session_id,)
            ).fetchone()
        return None if row is None else runtime_session_record_from_row(row)

    def get_latest_runtime_session(self) -> RuntimeSessionRecord | None:
        with self._runtime_db() as connection:
            row = connection.execute(
                "SELECT * FROM runtime_sessions ORDER BY created_at DESC, id DESC LIMIT 1"
            ).fetchone()
        return None if row is None else runtime_session_record_from_row(row)

    def close_runtime_session(self, session_id: str, status: str = "closed") -> int:
        with self._runtime_db() as connection:
            cursor = connection.execute(
                "UPDATE runtime_sessions SET status = ?, closed_at = ? "
                "WHERE id = ? AND closed_at IS NULL",
                (status, datetime.now(UTC).isoformat(), session_id),
            )
            return cursor.rowcount

    def insert_runtime_action(self, record: RuntimeActionRecord) -> None:
        values = asdict(record)
        columns = ", ".join(values)
        placeholders = ", ".join("?" for _ in values)
        with self._runtime_db() as connection:
            connection.execute(
                f"INSERT INTO runtime_actions ({columns}) VALUES ({placeholders})",
                tuple(values.values()),
            )

    def next_runtime_sequence(self, session_id: str) -> int:
        with self._runtime_db() as connection:
            row = connection.execute(
                "SELECT COALESCE(MAX(sequence_number), 0) + 1 FROM runtime_actions "
                "WHERE session_id = ?",
                (session_id,),
            ).fetchone()
        return int(row[0])

    def insert_runtime_decision(self, record: RuntimeDecisionRecord) -> None:
        values = asdict(record)
        columns = ", ".join(values)
        placeholders = ", ".join("?" for _ in values)
        with self._runtime_db() as connection:
            connection.execute(
                f"INSERT INTO runtime_decisions ({columns}) VALUES ({placeholders})",
                tuple(values.values()),
            )

    def list_runtime_actions(self, session_id: str) -> tuple[RuntimeTimelineEntry, ...]:
        with self._runtime_db() as connection:
            action_rows = connection.execute(
                "SELECT * FROM runtime_actions WHERE session_id = ? ORDER BY sequence_number ASC",
                (session_id,),
            ).fetchall()
            decision_rows = connection.execute(
                "SELECT * FROM runtime_decisions WHERE action_id IN "
                "(SELECT id FROM runtime_actions WHERE session_id = ?) "
                "ORDER BY created_at ASC, rowid ASC",
                (session_id,),
            ).fetchall()
        decisions_by_action: dict[str, list[RuntimeDecisionRecord]] = {}
        for row in decision_rows:
            decision = runtime_decision_record_from_row(row)
            decisions_by_action.setdefault(decision.action_id, []).append(decision)
        return tuple(
            RuntimeTimelineEntry(
                action=runtime_action_record_from_row(row),
                decisions=tuple(decisions_by_action.get(str(row["id"]), ())),
            )
            for row in action_rows
        )

    def insert_runtime_staged_action(self, record: RuntimeStagedActionRecord) -> None:
        values = asdict(record)
        values["original_existed"] = int(record.original_existed)
        columns = ", ".join(values)
        placeholders = ", ".join("?" for _ in values)
        with self._runtime_db() as connection:
            connection.execute(
                f"INSERT INTO runtime_staged_actions ({columns}) VALUES ({placeholders})",
                tuple(values.values()),
            )

    def get_runtime_staged_action(self, staged_action_id: str) -> RuntimeStagedActionRecord | None:
        with self._runtime_db() as connection:
            row = connection.execute(
                "SELECT * FROM runtime_staged_actions WHERE id = ?",
                (staged_action_id,),
            ).fetchone()
        return None if row is None else runtime_staged_action_record_from_row(row)

    def list_runtime_staged_actions(
        self, session_id: str, *, include_resolved: bool = True
    ) -> tuple[RuntimeStagedActionRecord, ...]:
        where = "session_id = ?"
        params: tuple[object, ...] = (session_id,)
        if not include_resolved:
            where += " AND status IN ('proposed', 'staged', 'approved')"
        with self._runtime_db() as connection:
            rows = connection.execute(
                "SELECT * FROM runtime_staged_actions WHERE "
                f"{where} ORDER BY created_at ASC, id ASC",
                params,
            ).fetchall()
        return tuple(runtime_staged_action_record_from_row(row) for row in rows)

    def update_runtime_staged_action_status(self, staged_action_id: str, status: str) -> int:
        with self._runtime_db() as connection:
            cursor = connection.execute(
                "UPDATE runtime_staged_actions SET status = ?, resolved_at = ? WHERE id = ?",
                (status, datetime.now(UTC).isoformat(), staged_action_id),
            )
            return cursor.rowcount


def _suite_record(row: sqlite3.Row | None) -> SuiteRunRecord | None:
    return None if row is None else _suite_record_required(row)


def _suite_record_required(row: sqlite3.Row) -> SuiteRunRecord:
    values: dict[str, Any] = dict(row)
    return SuiteRunRecord(**values)


def agent_record_from_row(row: sqlite3.Row) -> AgentRunRecord:
    values: dict[str, Any] = dict(row)
    values["cost_available"] = bool(values["cost_available"])
    tags = json.loads(str(values.pop("task_tags_json")))
    values["task_tags"] = tuple(str(tag) for tag in tags)
    return AgentRunRecord(**values)


def runtime_session_record_from_row(row: sqlite3.Row) -> RuntimeSessionRecord:
    return RuntimeSessionRecord(**dict(row))


def runtime_action_record_from_row(row: sqlite3.Row) -> RuntimeActionRecord:
    return RuntimeActionRecord(**dict(row))


def runtime_decision_record_from_row(row: sqlite3.Row) -> RuntimeDecisionRecord:
    return RuntimeDecisionRecord(**dict(row))


def runtime_staged_action_record_from_row(row: sqlite3.Row) -> RuntimeStagedActionRecord:
    values: dict[str, Any] = dict(row)
    values["original_existed"] = bool(values["original_existed"])
    return RuntimeStagedActionRecord(**values)
