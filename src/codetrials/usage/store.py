"""Local usage metering — the metrics future pricing depends on.

Usage events record *what happened* (event type and quantity), never any source
code, diffs, logs, prompts, or secrets.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

# The metered event types.
EVENT_TYPES: frozenset[str] = frozenset(
    {
        "report_uploaded",
        "agent_run_recorded",
        "github_pr_evaluated",
        "policy_check_run",
        "security_scan_run",
        "evidence_bundle_exported",
        "cloud_report_viewed",
        "runner_minutes_used",
        "artifact_storage_bytes",
    }
)

# Field names that must never appear in usage metadata.
_FORBIDDEN_META = frozenset(
    {"diff", "patch", "prompt", "logs", "secret", "source", "code", "path", "file"}
)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS usage_events (
    id TEXT PRIMARY KEY,
    org_id TEXT,
    project_id TEXT,
    user_id TEXT,
    event_type TEXT NOT NULL,
    quantity REAL NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    metadata_json TEXT
);
"""


class UsageError(ValueError):
    """Raised when a usage event is invalid or unsafe."""


@dataclass(frozen=True, slots=True)
class UsageEvent:
    event_type: str
    quantity: float
    created_at: str


class UsageStore:
    def __init__(self, repo_root: Path) -> None:
        self.path = repo_root / ".codetrials" / "usage.db"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as connection, connection:
            connection.executescript(_SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, isolation_level=None)
        connection.row_factory = sqlite3.Row
        return connection

    def record(
        self,
        event_type: str,
        *,
        quantity: float = 1.0,
        org_id: str | None = None,
        project_id: str | None = None,
        metadata: dict[str, str] | None = None,
    ) -> None:
        if event_type not in EVENT_TYPES:
            raise UsageError(f"unknown usage event: {event_type}")
        if metadata and _FORBIDDEN_META & {k.lower() for k in metadata}:
            raise UsageError("usage metadata must not contain code/diffs/paths/secrets")
        with closing(self._connect()) as connection, connection:
            connection.execute(
                "INSERT INTO usage_events (id, org_id, project_id, user_id, event_type, "
                "quantity, created_at, metadata_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    f"use-{uuid.uuid4().hex[:12]}",
                    org_id,
                    project_id,
                    None,
                    event_type,
                    quantity,
                    datetime.now(UTC).isoformat(),
                    json.dumps(metadata) if metadata else None,
                ),
            )

    def recent(self, limit: int = 20) -> tuple[UsageEvent, ...]:
        with closing(self._connect()) as connection, connection:
            rows = connection.execute(
                "SELECT event_type, quantity, created_at FROM usage_events "
                "ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return tuple(
            UsageEvent(str(r["event_type"]), float(r["quantity"]), str(r["created_at"]))
            for r in rows
        )

    def monthly_summary(self, month: str | None = None) -> dict[str, float]:
        """Sum quantities by event type for the given YYYY-MM (default: current)."""
        prefix = month or datetime.now(UTC).strftime("%Y-%m")
        with closing(self._connect()) as connection, connection:
            rows = connection.execute(
                "SELECT event_type, SUM(quantity) AS total FROM usage_events "
                "WHERE created_at LIKE ? GROUP BY event_type",
                (f"{prefix}%",),
            ).fetchall()
        return {str(r["event_type"]): float(r["total"]) for r in rows}
