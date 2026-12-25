"""Store imported third-party findings, clearly marked as third-party."""

from __future__ import annotations

import sqlite3
import uuid
from datetime import UTC, datetime
from pathlib import Path

from codetrials.importers.parsers import ImportedFinding

_SCHEMA = """
CREATE TABLE IF NOT EXISTS imported_findings (
    id TEXT PRIMARY KEY,
    source_tool TEXT NOT NULL,
    rule_id TEXT NOT NULL,
    severity TEXT NOT NULL,
    message TEXT NOT NULL,
    file_path TEXT,
    imported_at TEXT NOT NULL
);
"""


class ImportsStore:
    def __init__(self, repo_root: Path) -> None:
        self._path = repo_root / ".codetrials" / "imports.db"
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(_SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._path)
        conn.row_factory = sqlite3.Row
        return conn

    def add_many(self, findings: list[ImportedFinding]) -> int:
        now = datetime.now(UTC).isoformat()
        with self._connect() as conn:
            for finding in findings:
                conn.execute(
                    "INSERT INTO imported_findings "
                    "(id, source_tool, rule_id, severity, message, file_path, imported_at) "
                    "VALUES (?,?,?,?,?,?,?)",
                    (
                        f"imp-{uuid.uuid4().hex[:12]}", finding.source_tool, finding.rule_id,
                        finding.severity, finding.message, finding.file_path, now,
                    ),
                )
        return len(findings)

    def list(self) -> list[ImportedFinding]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM imported_findings ORDER BY imported_at DESC"
            ).fetchall()
        return [
            ImportedFinding(
                r["source_tool"], r["rule_id"], r["severity"], r["message"], r["file_path"]
            )
            for r in rows
        ]
