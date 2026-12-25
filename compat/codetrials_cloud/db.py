"""SQLite storage for the minimal hosted report backend.

SQLite keeps the reference backend self-contained and testable; the same schema
maps directly to Postgres for a production deployment.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    email TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS organizations (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    slug TEXT UNIQUE,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS memberships (
    id TEXT PRIMARY KEY,
    org_id TEXT NOT NULL,
    user_id TEXT,
    role TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    org_id TEXT NOT NULL,
    name TEXT NOT NULL,
    repo_host TEXT,
    repo_full_name TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS api_tokens (
    id TEXT PRIMARY KEY,
    org_id TEXT,
    user_id TEXT,
    token_hash TEXT NOT NULL UNIQUE,
    name TEXT,
    created_at TEXT NOT NULL,
    revoked_at TEXT
);
CREATE TABLE IF NOT EXISTS uploaded_reports (
    id TEXT PRIMARY KEY,
    org_id TEXT,
    project_id TEXT,
    user_id TEXT,
    visibility TEXT NOT NULL,
    title TEXT,
    suite_run_id TEXT,
    created_at TEXT NOT NULL,
    summary_json TEXT NOT NULL,
    evidence_manifest_json TEXT,
    public_slug TEXT UNIQUE
);
CREATE TABLE IF NOT EXISTS leads (
    id TEXT PRIMARY KEY,
    name TEXT,
    email TEXT,
    company TEXT,
    repo_hosting TEXT,
    agents_used TEXT,
    team_size TEXT,
    interest TEXT,
    created_at TEXT NOT NULL
);
"""


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path, isolation_level=None)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode=WAL")
    return connection


def initialize(db_path: Path) -> None:
    with connect(db_path) as connection:
        connection.executescript(_SCHEMA)
