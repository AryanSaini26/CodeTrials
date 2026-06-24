"""A local, file-backed job queue for self-hosted evaluation runs.

This is a single-host queue, not a distributed system. It lets you enqueue suite
runs and have a worker process them one at a time (or in a batch), with crash-safe
claiming via a SQLite transaction. It deliberately does not add hosted infra.
"""

from __future__ import annotations

import sqlite3
import uuid
from datetime import UTC, datetime
from pathlib import Path

from codetrials.queue.models import Job, JobStatus

_SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    suite_path TEXT NOT NULL,
    agents TEXT NOT NULL,
    attempts INTEGER,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    started_at TEXT,
    finished_at TEXT,
    suite_run_id TEXT,
    error TEXT
);
"""


class JobQueue:
    """SQLite-backed FIFO queue of evaluation jobs."""

    def __init__(self, root: Path) -> None:
        self.path = root / ".codetrials" / "queue" / "queue.db"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.executescript(_SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode=WAL")
        return connection

    def add(
        self,
        suite_path: str,
        *,
        agents: tuple[str, ...] = (),
        attempts: int | None = None,
    ) -> Job:
        job = Job(
            id=f"job-{uuid.uuid4().hex[:12]}",
            suite_path=suite_path,
            agents=agents,
            attempts=attempts,
            status="queued",
            created_at=datetime.now(UTC).isoformat(),
        )
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO jobs (id, suite_path, agents, attempts, status, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    job.id,
                    job.suite_path,
                    "\n".join(job.agents),
                    job.attempts,
                    job.status,
                    job.created_at,
                ),
            )
        return job

    def list_jobs(self, *, status: JobStatus | None = None) -> tuple[Job, ...]:
        query = "SELECT * FROM jobs"
        params: tuple[str, ...] = ()
        if status is not None:
            query += " WHERE status = ?"
            params = (status,)
        query += " ORDER BY created_at"
        with self._connect() as connection:
            rows = connection.execute(query, params).fetchall()
        return tuple(_job_from_row(row) for row in rows)

    def get(self, job_id: str) -> Job | None:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return None if row is None else _job_from_row(row)

    def claim_next(self) -> Job | None:
        """Atomically mark the oldest queued job as running and return it."""
        now = datetime.now(UTC).isoformat()
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT * FROM jobs WHERE status = 'queued' ORDER BY created_at LIMIT 1"
            ).fetchone()
            if row is None:
                connection.execute("COMMIT")
                return None
            job_id = str(row["id"])
            connection.execute(
                "UPDATE jobs SET status = 'running', started_at = ? WHERE id = ?",
                (now, job_id),
            )
            connection.execute("COMMIT")
            updated = connection.execute(
                "SELECT * FROM jobs WHERE id = ?", (job_id,)
            ).fetchone()
        return _job_from_row(updated)

    def complete(self, job_id: str, *, suite_run_id: str) -> None:
        self._finish(job_id, "done", suite_run_id=suite_run_id, error=None)

    def fail(self, job_id: str, *, error: str) -> None:
        self._finish(job_id, "failed", suite_run_id=None, error=error)

    def clear(self, *, status: JobStatus | None = None) -> int:
        with self._connect() as connection:
            if status is None:
                cursor = connection.execute("DELETE FROM jobs")
            else:
                cursor = connection.execute("DELETE FROM jobs WHERE status = ?", (status,))
            return cursor.rowcount

    def _finish(
        self, job_id: str, status: JobStatus, *, suite_run_id: str | None, error: str | None
    ) -> None:
        with self._connect() as connection:
            connection.execute(
                "UPDATE jobs SET status = ?, finished_at = ?, suite_run_id = ?, error = ? "
                "WHERE id = ?",
                (status, datetime.now(UTC).isoformat(), suite_run_id, error, job_id),
            )


def _job_from_row(row: sqlite3.Row) -> Job:
    agents = tuple(part for part in str(row["agents"]).split("\n") if part)
    return Job(
        id=str(row["id"]),
        suite_path=str(row["suite_path"]),
        agents=agents,
        attempts=row["attempts"],
        status=str(row["status"]),  # type: ignore[arg-type]
        created_at=str(row["created_at"]),
        started_at=row["started_at"],
        finished_at=row["finished_at"],
        suite_run_id=row["suite_run_id"],
        error=row["error"],
    )
