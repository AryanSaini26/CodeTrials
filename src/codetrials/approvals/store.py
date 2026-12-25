"""A local approval queue for risky AI-generated changes.

When a policy decides a change ``require_approval``, CodeTrials records a pending
approval. A human resolves it, and the decision becomes part of the audit trail.
"""

from __future__ import annotations

import sqlite3
import uuid
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

ApprovalStatus = Literal["pending", "approved", "rejected"]

_SCHEMA = """
CREATE TABLE IF NOT EXISTS approvals (
    id TEXT PRIMARY KEY,
    agent TEXT,
    source TEXT,
    pr TEXT,
    files_changed INTEGER NOT NULL DEFAULT 0,
    risk_findings TEXT,
    policy_rule TEXT,
    hidden_status TEXT,
    recommended_decision TEXT,
    runtime_session_id TEXT,
    runtime_action_id TEXT,
    staged_action_id TEXT,
    action_summary TEXT,
    risk_score REAL,
    status TEXT NOT NULL,
    reason TEXT,
    created_at TEXT NOT NULL,
    resolved_at TEXT
);
"""

_ADDED_COLUMNS: dict[str, str] = {
    "runtime_session_id": "TEXT",
    "runtime_action_id": "TEXT",
    "staged_action_id": "TEXT",
    "action_summary": "TEXT",
    "risk_score": "REAL",
}


@dataclass(frozen=True, slots=True)
class Approval:
    id: str
    agent: str | None
    source: str | None
    pr: str | None
    files_changed: int
    risk_findings: str | None
    policy_rule: str | None
    hidden_status: str | None
    recommended_decision: str | None
    runtime_session_id: str | None
    runtime_action_id: str | None
    staged_action_id: str | None
    action_summary: str | None
    risk_score: float | None
    status: ApprovalStatus
    reason: str | None
    created_at: str
    resolved_at: str | None


class ApprovalStore:
    def __init__(self, repo_root: Path) -> None:
        self.path = repo_root / ".codetrials" / "approvals.db"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as connection, connection:
            connection.executescript(_SCHEMA)
            connection.execute("BEGIN IMMEDIATE")
            columns = {
                str(row["name"])
                for row in connection.execute("PRAGMA table_info(approvals)").fetchall()
            }
            for column, definition in _ADDED_COLUMNS.items():
                if column not in columns:
                    connection.execute(f"ALTER TABLE approvals ADD COLUMN {column} {definition}")

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, isolation_level=None)
        connection.row_factory = sqlite3.Row
        return connection

    def create(
        self,
        *,
        agent: str | None = None,
        source: str | None = None,
        pr: str | None = None,
        files_changed: int = 0,
        risk_findings: str | None = None,
        policy_rule: str | None = None,
        hidden_status: str | None = None,
        recommended_decision: str | None = None,
        runtime_session_id: str | None = None,
        runtime_action_id: str | None = None,
        staged_action_id: str | None = None,
        action_summary: str | None = None,
        risk_score: float | None = None,
    ) -> Approval:
        approval_id = f"appr-{uuid.uuid4().hex[:12]}"
        created_at = datetime.now(UTC).isoformat()
        with closing(self._connect()) as connection, connection:
            connection.execute(
                "INSERT INTO approvals (id, agent, source, pr, files_changed, risk_findings, "
                "policy_rule, hidden_status, recommended_decision, runtime_session_id, "
                "runtime_action_id, staged_action_id, action_summary, risk_score, status, "
                "created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)",
                (
                    approval_id,
                    agent,
                    source,
                    pr,
                    files_changed,
                    risk_findings,
                    policy_rule,
                    hidden_status,
                    recommended_decision,
                    runtime_session_id,
                    runtime_action_id,
                    staged_action_id,
                    action_summary,
                    risk_score,
                    created_at,
                ),
            )
        result = self.get(approval_id)
        assert result is not None
        return result

    def list_approvals(self, *, status: ApprovalStatus | None = None) -> tuple[Approval, ...]:
        query = "SELECT * FROM approvals"
        params: tuple[str, ...] = ()
        if status is not None:
            query += " WHERE status = ?"
            params = (status,)
        query += " ORDER BY created_at DESC"
        with closing(self._connect()) as connection, connection:
            rows = connection.execute(query, params).fetchall()
        return tuple(_from_row(row) for row in rows)

    def get(self, approval_id: str) -> Approval | None:
        with closing(self._connect()) as connection, connection:
            row = connection.execute(
                "SELECT * FROM approvals WHERE id = ?", (approval_id,)
            ).fetchone()
        return None if row is None else _from_row(row)

    def resolve(self, approval_id: str, *, status: ApprovalStatus, reason: str) -> Approval:
        existing = self.get(approval_id)
        if existing is None:
            raise ValueError(f"unknown approval: {approval_id}")
        if existing.status != "pending":
            raise ValueError(f"approval {approval_id} is already {existing.status}")
        with closing(self._connect()) as connection, connection:
            result = connection.execute(
                "UPDATE approvals SET status = ?, reason = ?, resolved_at = ? "
                "WHERE id = ? AND status='pending'",
                (status, reason, datetime.now(UTC).isoformat(), approval_id),
            )
            if result.rowcount != 1:
                raise ValueError(f"approval {approval_id} already resolved")
        resolved = self.get(approval_id)
        assert resolved is not None
        return resolved


def _from_row(row: sqlite3.Row) -> Approval:
    return Approval(
        id=str(row["id"]),
        agent=row["agent"],
        source=row["source"],
        pr=row["pr"],
        files_changed=int(row["files_changed"]),
        risk_findings=row["risk_findings"],
        policy_rule=row["policy_rule"],
        hidden_status=row["hidden_status"],
        recommended_decision=row["recommended_decision"],
        runtime_session_id=row["runtime_session_id"],
        runtime_action_id=row["runtime_action_id"],
        staged_action_id=row["staged_action_id"],
        action_summary=row["action_summary"],
        risk_score=None if row["risk_score"] is None else float(row["risk_score"]),
        status=str(row["status"]),  # type: ignore[arg-type]
        reason=row["reason"],
        created_at=str(row["created_at"]),
        resolved_at=row["resolved_at"],
    )
