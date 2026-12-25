"""SQLite connection and migration management."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path
from time import monotonic, sleep

_SCHEMA_VERSION = 4
#: Public alias of the current history database schema version.
SCHEMA_VERSION = _SCHEMA_VERSION

_SCHEMA = """
CREATE TABLE IF NOT EXISTS suite_runs (
  id TEXT PRIMARY KEY,
  suite_name TEXT NOT NULL,
  suite_path TEXT NOT NULL,
  repo_root TEXT NOT NULL,
  base_commit TEXT,
  started_at TEXT NOT NULL,
  finished_at TEXT,
  status TEXT NOT NULL,
  total_runs INTEGER NOT NULL DEFAULT 0,
  passed_runs INTEGER NOT NULL DEFAULT 0,
  failed_runs INTEGER NOT NULL DEFAULT 0,
  blocked_runs INTEGER NOT NULL DEFAULT 0,
  error_runs INTEGER NOT NULL DEFAULT 0,
  average_score REAL NOT NULL DEFAULT 0,
  artifact_directory TEXT NOT NULL,
  report_json_path TEXT,
  report_html_path TEXT
);
CREATE TABLE IF NOT EXISTS agent_runs (
  id TEXT PRIMARY KEY,
  suite_run_id TEXT NOT NULL REFERENCES suite_runs(id) ON DELETE CASCADE,
  run_id TEXT NOT NULL UNIQUE,
  agent_name TEXT NOT NULL,
  task_id TEXT NOT NULL,
  task_title TEXT NOT NULL,
  attempt INTEGER NOT NULL DEFAULT 1,
  status TEXT NOT NULL,
  grade TEXT NOT NULL,
  final_score REAL NOT NULL,
  risk_penalty REAL NOT NULL,
  duration_ms INTEGER NOT NULL,
  base_commit TEXT,
  artifact_directory TEXT NOT NULL,
  worktree_path TEXT,
  error TEXT,
  estimated_cost_usd REAL,
  cost_available INTEGER NOT NULL DEFAULT 0,
  task_tags_json TEXT NOT NULL DEFAULT '[]'
);
CREATE TABLE IF NOT EXISTS verification_results (
  id TEXT PRIMARY KEY,
  agent_run_id TEXT NOT NULL REFERENCES agent_runs(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  required INTEGER NOT NULL,
  passed INTEGER NOT NULL,
  weight REAL NOT NULL,
  exit_code INTEGER NOT NULL,
  duration_ms INTEGER NOT NULL,
  timed_out INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS diff_summaries (
  id TEXT PRIMARY KEY,
  agent_run_id TEXT NOT NULL UNIQUE REFERENCES agent_runs(id) ON DELETE CASCADE,
  files_changed INTEGER NOT NULL,
  lines_added INTEGER NOT NULL,
  lines_deleted INTEGER NOT NULL,
  binary_files INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS changed_files (
  id TEXT PRIMARY KEY,
  agent_run_id TEXT NOT NULL REFERENCES agent_runs(id) ON DELETE CASCADE,
  file_path TEXT NOT NULL,
  change_type TEXT NOT NULL DEFAULT 'modified'
);
CREATE TABLE IF NOT EXISTS risk_findings (
  id TEXT PRIMARY KEY,
  agent_run_id TEXT NOT NULL REFERENCES agent_runs(id) ON DELETE CASCADE,
  category TEXT NOT NULL,
  severity TEXT NOT NULL,
  message TEXT NOT NULL,
  blocking INTEGER NOT NULL,
  file_path TEXT
);
CREATE INDEX IF NOT EXISTS idx_suite_runs_started ON suite_runs(started_at DESC);
CREATE INDEX IF NOT EXISTS idx_agent_runs_suite ON agent_runs(suite_run_id);
CREATE INDEX IF NOT EXISTS idx_agent_runs_run_id ON agent_runs(run_id);
CREATE INDEX IF NOT EXISTS idx_verification_agent ON verification_results(agent_run_id);
CREATE INDEX IF NOT EXISTS idx_changed_files_agent ON changed_files(agent_run_id);
CREATE INDEX IF NOT EXISTS idx_findings_agent ON risk_findings(agent_run_id);
"""

_RUNTIME_SCHEMA = """
CREATE TABLE IF NOT EXISTS runtime_sessions (
  id TEXT PRIMARY KEY,
  org_id TEXT,
  project_id TEXT,
  repo_id TEXT NOT NULL,
  agent_name TEXT NOT NULL,
  agent_version TEXT,
  requester TEXT,
  raw_intent TEXT NOT NULL,
  normalized_intent_json TEXT NOT NULL,
  status TEXT NOT NULL,
  policy_id TEXT,
  sandbox_id TEXT,
  created_at TEXT NOT NULL,
  closed_at TEXT
);
CREATE TABLE IF NOT EXISTS runtime_actions (
  id TEXT PRIMARY KEY,
  session_id TEXT NOT NULL REFERENCES runtime_sessions(id) ON DELETE CASCADE,
  sequence_number INTEGER NOT NULL,
  action_type TEXT NOT NULL,
  proposed_payload_json TEXT NOT NULL,
  normalized_payload_json TEXT NOT NULL,
  risk_score REAL NOT NULL DEFAULT 0,
  status TEXT NOT NULL,
  created_at TEXT NOT NULL,
  UNIQUE(session_id, sequence_number)
);
CREATE TABLE IF NOT EXISTS runtime_decisions (
  id TEXT PRIMARY KEY,
  action_id TEXT NOT NULL REFERENCES runtime_actions(id) ON DELETE CASCADE,
  decision TEXT NOT NULL,
  reason_code TEXT NOT NULL,
  policy_rules_json TEXT NOT NULL,
  explanation TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_runtime_sessions_created ON runtime_sessions(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_runtime_actions_session
  ON runtime_actions(session_id, sequence_number);
CREATE INDEX IF NOT EXISTS idx_runtime_decisions_action ON runtime_decisions(action_id);
"""

_RUNTIME_STAGING_SCHEMA = """
CREATE TABLE IF NOT EXISTS runtime_staged_actions (
  id TEXT PRIMARY KEY,
  session_id TEXT NOT NULL REFERENCES runtime_sessions(id) ON DELETE CASCADE,
  action_type TEXT NOT NULL,
  file_path TEXT NOT NULL,
  status TEXT NOT NULL,
  proposed_content TEXT,
  original_content TEXT,
  original_existed INTEGER NOT NULL DEFAULT 0,
  diff_text TEXT NOT NULL,
  created_at TEXT NOT NULL,
  resolved_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_runtime_staged_session
  ON runtime_staged_actions(session_id, status, created_at);
"""


def _schema(connection: sqlite3.Connection, sql: str) -> None:
    # executescript implicitly commits, losing the writer lock between versions.
    statement = ""
    for line in sql.splitlines(keepends=True):
        statement += line
        if sqlite3.complete_statement(statement):
            connection.execute(statement)
            statement = ""
    if statement.strip():
        connection.execute(statement)


def initialize_database(repo_root: Path) -> Path:
    """Create or upgrade the repository-local database idempotently."""
    database_path = repo_root.resolve() / ".codetrials" / "codetrials.db"
    database_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect_database(database_path)) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        version = int(connection.execute("PRAGMA user_version").fetchone()[0])
        if version > _SCHEMA_VERSION:
            raise RuntimeError(
                f"database schema {version} is newer than supported schema {_SCHEMA_VERSION}"
            )
        if version < 1:
            _schema(connection, _SCHEMA)
            _schema(connection, _RUNTIME_SCHEMA)
            _schema(connection, _RUNTIME_STAGING_SCHEMA)
            version = _SCHEMA_VERSION
        if version < 2:
            connection.execute(
                "ALTER TABLE agent_runs ADD COLUMN task_tags_json TEXT NOT NULL DEFAULT '[]'"
            )
            version = 2
        if version < 3:
            _schema(connection, _RUNTIME_SCHEMA)
            version = 3
        if version < 4:
            _schema(connection, _RUNTIME_STAGING_SCHEMA)
            version = 4
        connection.execute(f"PRAGMA user_version = {version}")
        connection.commit()
    return database_path


def _enable_wal(connection: sqlite3.Connection) -> None:
    # Concurrent first opens can hit SQLITE_BUSY during the lock upgrade,
    # before the migration transaction. SQLite may skip its busy handler here.
    deadline = monotonic() + 5.0
    while True:
        try:
            connection.execute("PRAGMA journal_mode = WAL")
            return
        except sqlite3.OperationalError as error:
            # Extended codes such as SQLITE_BUSY_RECOVERY share the low byte.
            if error.sqlite_errorcode & 0xFF != sqlite3.SQLITE_BUSY or monotonic() >= deadline:
                raise
            sleep(0.01)


def connect_database(database_path: Path) -> sqlite3.Connection:
    """Open a configured SQLite connection."""
    connection = sqlite3.connect(database_path, timeout=0.0)
    try:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        _enable_wal(connection)
        connection.execute("PRAGMA busy_timeout = 5000")
        return connection
    except BaseException:
        connection.close()
        raise
