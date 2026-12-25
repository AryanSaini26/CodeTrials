"""SQLite store for team collaboration on findings and policy exceptions."""

from __future__ import annotations

import sqlite3
import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path

_SCHEMA = """
CREATE TABLE IF NOT EXISTS finding_assignments (
    finding_id TEXT PRIMARY KEY, assignee TEXT NOT NULL, assigned_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS finding_comments (
    id TEXT PRIMARY KEY, finding_id TEXT NOT NULL, author TEXT NOT NULL,
    body TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS risk_acceptances (
    finding_id TEXT PRIMARY KEY, reason TEXT NOT NULL, expires TEXT NOT NULL,
    accepted_by TEXT NOT NULL, accepted_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS policy_exceptions (
    id TEXT PRIMARY KEY, scope TEXT NOT NULL, reason TEXT NOT NULL,
    expires TEXT NOT NULL, created_by TEXT NOT NULL, created_at TEXT NOT NULL
);
"""


class CollaborationError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Assignment:
    finding_id: str
    assignee: str
    assigned_at: str


@dataclass(frozen=True, slots=True)
class Comment:
    id: str
    finding_id: str
    author: str
    body: str
    created_at: str


@dataclass(frozen=True, slots=True)
class RiskAcceptance:
    finding_id: str
    reason: str
    expires: str
    accepted_by: str
    accepted_at: str

    def is_expired(self, today: date | None = None) -> bool:
        moment = today or datetime.now(UTC).date()
        return date.fromisoformat(self.expires) < moment


@dataclass(frozen=True, slots=True)
class PolicyException:
    id: str
    scope: str
    reason: str
    expires: str
    created_by: str
    created_at: str

    def is_expired(self, today: date | None = None) -> bool:
        moment = today or datetime.now(UTC).date()
        return date.fromisoformat(self.expires) < moment


def _validate_expiry(expires: str) -> str:
    try:
        date.fromisoformat(expires)
    except ValueError as error:
        raise CollaborationError(f"invalid --expires date {expires!r}; use YYYY-MM-DD") from error
    return expires


class CollaborationStore:
    def __init__(self, repo_root: Path) -> None:
        self._path = repo_root / ".codetrials" / "collaboration.db"
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(_SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._path)
        conn.row_factory = sqlite3.Row
        return conn

    def _now(self) -> str:
        return datetime.now(UTC).isoformat()

    def assign(self, finding_id: str, assignee: str) -> Assignment:
        if not assignee:
            raise CollaborationError("an assignee is required")
        entry = Assignment(finding_id, assignee, self._now())
        with self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO finding_assignments "
                "(finding_id, assignee, assigned_at) VALUES (?,?,?)",
                (entry.finding_id, entry.assignee, entry.assigned_at),
            )
        return entry

    def comment(self, finding_id: str, author: str, body: str) -> Comment:
        if not body.strip():
            raise CollaborationError("a comment body is required")
        entry = Comment(f"c-{uuid.uuid4().hex[:12]}", finding_id, author, body, self._now())
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO finding_comments (id, finding_id, author, body, created_at) "
                "VALUES (?,?,?,?,?)",
                (entry.id, entry.finding_id, entry.author, entry.body, entry.created_at),
            )
        return entry

    def accept_risk(
        self, finding_id: str, reason: str, expires: str, accepted_by: str = "local"
    ) -> RiskAcceptance:
        if not reason.strip():
            raise CollaborationError("risk acceptance requires a reason")
        _validate_expiry(expires)
        entry = RiskAcceptance(finding_id, reason, expires, accepted_by, self._now())
        with self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO risk_acceptances "
                "(finding_id, reason, expires, accepted_by, accepted_at) VALUES (?,?,?,?,?)",
                (finding_id, reason, expires, accepted_by, entry.accepted_at),
            )
        return entry

    def add_exception(
        self, scope: str, reason: str, expires: str, created_by: str = "local"
    ) -> PolicyException:
        if not reason.strip():
            raise CollaborationError("a policy exception requires a reason")
        _validate_expiry(expires)
        entry = PolicyException(
            f"e-{uuid.uuid4().hex[:12]}", scope, reason, expires, created_by, self._now()
        )
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO policy_exceptions "
                "(id, scope, reason, expires, created_by, created_at) VALUES (?,?,?,?,?,?)",
                (entry.id, scope, reason, expires, created_by, entry.created_at),
            )
        return entry

    def list_assignments(self) -> list[Assignment]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM finding_assignments ORDER BY assigned_at DESC"
            ).fetchall()
        return [Assignment(r["finding_id"], r["assignee"], r["assigned_at"]) for r in rows]

    def list_comments(self, finding_id: str | None = None) -> list[Comment]:
        with self._connect() as conn:
            if finding_id is None:
                rows = conn.execute(
                    "SELECT * FROM finding_comments ORDER BY created_at"
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM finding_comments WHERE finding_id = ? ORDER BY created_at",
                    (finding_id,),
                ).fetchall()
        return [
            Comment(r["id"], r["finding_id"], r["author"], r["body"], r["created_at"])
            for r in rows
        ]

    def list_risk_acceptances(self) -> list[RiskAcceptance]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM risk_acceptances ORDER BY accepted_at DESC"
            ).fetchall()
        return [
            RiskAcceptance(
                r["finding_id"], r["reason"], r["expires"], r["accepted_by"], r["accepted_at"]
            )
            for r in rows
        ]

    def list_exceptions(self) -> list[PolicyException]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM policy_exceptions ORDER BY created_at DESC"
            ).fetchall()
        return [
            PolicyException(
                r["id"], r["scope"], r["reason"], r["expires"], r["created_by"], r["created_at"]
            )
            for r in rows
        ]
