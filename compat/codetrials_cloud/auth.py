"""Token hashing and verification for the hosted backend."""

from __future__ import annotations

import hashlib
import secrets
import sqlite3
import uuid
from datetime import UTC, datetime


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_token(
    connection: sqlite3.Connection, *, name: str | None = None, org_id: str | None = None
) -> str:
    """Create a new API token, store its hash, and return the raw token once."""
    raw = f"ct_{secrets.token_urlsafe(24)}"
    connection.execute(
        "INSERT INTO api_tokens (id, org_id, user_id, token_hash, name, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (
            f"tok-{uuid.uuid4().hex[:12]}",
            org_id,
            None,
            hash_token(raw),
            name,
            datetime.now(UTC).isoformat(),
        ),
    )
    return raw


def token_is_valid(connection: sqlite3.Connection, token: str) -> bool:
    row = connection.execute(
        "SELECT revoked_at FROM api_tokens WHERE token_hash = ?", (hash_token(token),)
    ).fetchone()
    return row is not None and row["revoked_at"] is None


def token_org(connection: sqlite3.Connection, token: str) -> str | None:
    """Return the org_id a token is scoped to, or None."""
    row = connection.execute(
        "SELECT org_id, revoked_at FROM api_tokens WHERE token_hash = ?", (hash_token(token),)
    ).fetchone()
    if row is None or row["revoked_at"] is not None:
        return None
    return row["org_id"]
