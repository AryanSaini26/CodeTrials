"""Organization and project management for the multi-tenant hosted beta."""

from __future__ import annotations

import re
import sqlite3
import uuid
from datetime import UTC, datetime
from typing import cast

_SLUG = re.compile(r"[^a-z0-9]+")

VALID_ROLES = ("owner", "admin", "developer", "viewer", "runner")


def slugify(name: str) -> str:
    return _SLUG.sub("-", name.lower()).strip("-") or "org"


def create_org(connection: sqlite3.Connection, name: str) -> dict[str, str]:
    """Create an organization with a unique slug and an owner membership."""
    org_id = f"org-{uuid.uuid4().hex[:12]}"
    base = slugify(name)
    slug = base
    suffix = 1
    while connection.execute(
        "SELECT 1 FROM organizations WHERE slug = ?", (slug,)
    ).fetchone():
        suffix += 1
        slug = f"{base}-{suffix}"
    now = datetime.now(UTC).isoformat()
    connection.execute(
        "INSERT INTO organizations (id, name, slug, created_at) VALUES (?, ?, ?, ?)",
        (org_id, name, slug, now),
    )
    connection.execute(
        "INSERT INTO memberships (id, org_id, user_id, role, created_at) VALUES (?, ?, ?, ?, ?)",
        (f"mem-{uuid.uuid4().hex[:12]}", org_id, None, "owner", now),
    )
    return {"id": org_id, "slug": slug, "name": name}


def list_orgs(connection: sqlite3.Connection) -> list[dict[str, str]]:
    rows = connection.execute(
        "SELECT id, name, slug FROM organizations ORDER BY created_at"
    ).fetchall()
    return [
        {"id": str(r["id"]), "name": str(r["name"]), "slug": str(r["slug"])} for r in rows
    ]


def create_project(
    connection: sqlite3.Connection,
    org_id: str,
    name: str,
    *,
    repo_host: str | None = None,
    repo_full_name: str | None = None,
) -> dict[str, str]:
    project_id = f"prj-{uuid.uuid4().hex[:12]}"
    connection.execute(
        "INSERT INTO projects (id, org_id, name, repo_host, repo_full_name, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (project_id, org_id, name, repo_host, repo_full_name, datetime.now(UTC).isoformat()),
    )
    return {"id": project_id, "org_id": org_id, "name": name}


def list_projects(connection: sqlite3.Connection, org_id: str) -> list[dict[str, str]]:
    rows = connection.execute(
        "SELECT id, name, repo_full_name FROM projects WHERE org_id = ? ORDER BY created_at",
        (org_id,),
    ).fetchall()
    return [
        {
            "id": str(r["id"]),
            "name": str(r["name"]),
            "repo_full_name": cast("str | None", r["repo_full_name"]) or "",
        }
        for r in rows
    ]
