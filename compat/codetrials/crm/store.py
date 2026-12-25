"""A lightweight local CRM for tracking leads and pilot accounts."""

from __future__ import annotations

import sqlite3
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

_SCHEMA = """
CREATE TABLE IF NOT EXISTS leads (
    id TEXT PRIMARY KEY,
    name TEXT,
    email TEXT,
    company TEXT,
    role TEXT,
    team_size TEXT,
    agents_used TEXT,
    repo_host TEXT,
    status TEXT NOT NULL DEFAULT 'new',
    notes TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS pilot_accounts (
    id TEXT PRIMARY KEY,
    company TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    plan TEXT,
    start_date TEXT,
    end_date TEXT,
    success_criteria TEXT,
    next_step TEXT,
    created_at TEXT NOT NULL
);
"""


@dataclass(frozen=True, slots=True)
class Lead:
    id: str
    name: str | None
    email: str | None
    company: str | None
    status: str
    notes: str | None
    created_at: str


@dataclass(frozen=True, slots=True)
class Pilot:
    id: str
    company: str
    status: str
    plan: str | None
    success_criteria: str | None
    next_step: str | None
    created_at: str


class CrmStore:
    def __init__(self, repo_root: Path) -> None:
        self.path = repo_root / ".codetrials" / "crm.db"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.executescript(_SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, isolation_level=None)
        connection.row_factory = sqlite3.Row
        return connection

    # -- leads -----------------------------------------------------------
    def add_lead(
        self,
        *,
        name: str | None = None,
        email: str | None = None,
        company: str | None = None,
        role: str | None = None,
        team_size: str | None = None,
        agents_used: str | None = None,
        repo_host: str | None = None,
        notes: str | None = None,
    ) -> Lead:
        lead_id = f"lead-{uuid.uuid4().hex[:10]}"
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO leads (id, name, email, company, role, team_size, agents_used, "
                "repo_host, status, notes, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'new', ?, ?)",
                (
                    lead_id, name, email, company, role, team_size, agents_used,
                    repo_host, notes, datetime.now(UTC).isoformat(),
                ),
            )
        result = self.get_lead(lead_id)
        assert result is not None
        return result

    def get_lead(self, lead_id: str) -> Lead | None:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM leads WHERE id = ?", (lead_id,)).fetchone()
        return None if row is None else _lead(row)

    def list_leads(self) -> tuple[Lead, ...]:
        with self._connect() as connection:
            rows = connection.execute("SELECT * FROM leads ORDER BY created_at DESC").fetchall()
        return tuple(_lead(r) for r in rows)

    def update_lead(
        self, lead_id: str, *, status: str | None = None, notes: str | None = None
    ) -> Lead:
        if self.get_lead(lead_id) is None:
            raise ValueError(f"unknown lead: {lead_id}")
        with self._connect() as connection:
            if status is not None:
                connection.execute(
                    "UPDATE leads SET status = ? WHERE id = ?", (status, lead_id)
                )
            if notes is not None:
                connection.execute("UPDATE leads SET notes = ? WHERE id = ?", (notes, lead_id))
        result = self.get_lead(lead_id)
        assert result is not None
        return result

    # -- pilots ----------------------------------------------------------
    def create_pilot(
        self,
        company: str,
        *,
        plan: str | None = None,
        success_criteria: str | None = None,
        next_step: str | None = None,
    ) -> Pilot:
        pilot_id = f"pilot-{uuid.uuid4().hex[:10]}"
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO pilot_accounts (id, company, status, plan, success_criteria, "
                "next_step, created_at) VALUES (?, ?, 'active', ?, ?, ?, ?)",
                (
                    pilot_id, company, plan, success_criteria, next_step,
                    datetime.now(UTC).isoformat(),
                ),
            )
        result = self.get_pilot(pilot_id)
        assert result is not None
        return result

    def get_pilot(self, pilot_id: str) -> Pilot | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM pilot_accounts WHERE id = ?", (pilot_id,)
            ).fetchone()
        return None if row is None else _pilot(row)

    def list_pilots(self) -> tuple[Pilot, ...]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM pilot_accounts ORDER BY created_at DESC"
            ).fetchall()
        return tuple(_pilot(r) for r in rows)


def _lead(row: sqlite3.Row) -> Lead:
    return Lead(
        id=str(row["id"]), name=row["name"], email=row["email"], company=row["company"],
        status=str(row["status"]), notes=row["notes"], created_at=str(row["created_at"]),
    )


def _pilot(row: sqlite3.Row) -> Pilot:
    return Pilot(
        id=str(row["id"]), company=str(row["company"]), status=str(row["status"]),
        plan=row["plan"], success_criteria=row["success_criteria"],
        next_step=row["next_step"], created_at=str(row["created_at"]),
    )
