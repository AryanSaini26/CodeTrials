"""SQLite-backed, append-only audit log.

Entries record *that* a sensitive action happened — actor, org, project, action,
timestamp, and small non-sensitive metadata. They must never contain source
code, diffs, logs, prompts, secrets, or hidden outputs; a forbidden-key guard
enforces this and raises if violated.
"""

from __future__ import annotations

import csv
import io
import json
import sqlite3
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

AUDIT_ACTIONS: frozenset[str] = frozenset(
    {
        "user_login",
        "api_token_created",
        "api_token_revoked",
        "report_uploaded",
        "report_viewed",
        "report_deleted",
        "policy_changed",
        "policy_template_installed",
        "approval_requested",
        "approval_approved",
        "approval_rejected",
        "github_app_installed",
        "github_app_removed",
        "runner_registered",
        "runner_revoked",
        "evidence_exported",
        "cloud_upload_completed",
        "billing_plan_changed",
    }
)

# Metadata keys that would leak sensitive content are forbidden outright.
_FORBIDDEN_META: frozenset[str] = frozenset(
    {
        "source",
        "code",
        "diff",
        "patch",
        "prompt",
        "log",
        "logs",
        "secret",
        "secrets",
        "token",
        "password",
        "output",
        "hidden_output",
        "file_path",
        "path",
        "content",
        "body",
    }
)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS audit_log (
    id TEXT PRIMARY KEY,
    ts TEXT NOT NULL,
    actor TEXT NOT NULL,
    org TEXT,
    project TEXT,
    action TEXT NOT NULL,
    metadata TEXT NOT NULL DEFAULT '{}'
);
"""


class AuditLogError(ValueError):
    """Raised when an entry is invalid or would leak sensitive data."""


@dataclass(frozen=True, slots=True)
class AuditEntry:
    id: str
    ts: str
    actor: str
    org: str | None
    project: str | None
    action: str
    metadata: dict[str, str]


def _check_metadata(metadata: dict[str, str]) -> None:
    for key in metadata:
        if key.lower() in _FORBIDDEN_META:
            raise AuditLogError(f"forbidden audit metadata key: {key!r}")


class AuditLogStore:
    def __init__(self, repo_root: Path) -> None:
        self._path = repo_root / ".codetrials" / "audit-log.db"
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(_SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._path)
        conn.row_factory = sqlite3.Row
        return conn

    def record(
        self,
        action: str,
        *,
        actor: str,
        org: str | None = None,
        project: str | None = None,
        metadata: dict[str, str] | None = None,
    ) -> AuditEntry:
        if action not in AUDIT_ACTIONS:
            known = ", ".join(sorted(AUDIT_ACTIONS))
            raise AuditLogError(f"unknown audit action {action!r}; choose one of: {known}")
        meta = {str(k): str(v) for k, v in (metadata or {}).items()}
        _check_metadata(meta)
        entry = AuditEntry(
            id=f"al-{uuid.uuid4().hex[:12]}",
            ts=datetime.now(UTC).isoformat(),
            actor=actor,
            org=org,
            project=project,
            action=action,
            metadata=meta,
        )
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO audit_log (id, ts, actor, org, project, action, metadata) "
                "VALUES (?,?,?,?,?,?,?)",
                (
                    entry.id, entry.ts, entry.actor, entry.org, entry.project,
                    entry.action, json.dumps(entry.metadata),
                ),
            )
        return entry

    def list(self, *, limit: int = 200) -> list[AuditEntry]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM audit_log ORDER BY ts DESC LIMIT ?", (limit,)
            ).fetchall()
        return [self._row(r) for r in rows]

    def _row(self, row: sqlite3.Row) -> AuditEntry:
        meta_raw = cast("dict[str, object]", json.loads(row["metadata"] or "{}"))
        return AuditEntry(
            id=row["id"],
            ts=row["ts"],
            actor=row["actor"],
            org=row["org"],
            project=row["project"],
            action=row["action"],
            metadata={str(k): str(v) for k, v in meta_raw.items()},
        )


def entries_to_json(entries: list[AuditEntry]) -> str:
    return json.dumps(
        [
            {
                "id": e.id,
                "ts": e.ts,
                "actor": e.actor,
                "org": e.org,
                "project": e.project,
                "action": e.action,
                "metadata": e.metadata,
            }
            for e in entries
        ],
        indent=2,
    )


def entries_to_csv(entries: list[AuditEntry]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["id", "ts", "actor", "org", "project", "action", "metadata"])
    for e in entries:
        writer.writerow(
            [e.id, e.ts, e.actor, e.org or "", e.project or "", e.action,
             json.dumps(e.metadata)]
        )
    return buffer.getvalue()
