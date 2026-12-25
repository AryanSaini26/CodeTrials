"""Data deletion and export-before-delete for the hosted backend.

Deletions are irreversible. ``export_*`` returns the data so a caller can save it
before deleting. Deletion records counts only — never the deleted content.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class DeletionResult:
    reports: int
    tokens: int
    projects: int
    memberships: int
    orgs: int


def export_report(conn: sqlite3.Connection, report_id: str) -> dict[str, object] | None:
    row = conn.execute(
        "SELECT id, org_id, project_id, visibility, title, suite_run_id, created_at, "
        "summary_json FROM uploaded_reports WHERE id = ?",
        (report_id,),
    ).fetchone()
    return dict(row) if row is not None else None


def delete_report(conn: sqlite3.Connection, report_id: str) -> DeletionResult:
    cursor = conn.execute("DELETE FROM uploaded_reports WHERE id = ?", (report_id,))
    return DeletionResult(reports=cursor.rowcount, tokens=0, projects=0, memberships=0, orgs=0)


def export_org(conn: sqlite3.Connection, org_id: str) -> dict[str, object]:
    reports = [
        dict(r)
        for r in conn.execute(
            "SELECT id, project_id, visibility, title, suite_run_id, created_at, summary_json "
            "FROM uploaded_reports WHERE org_id = ?",
            (org_id,),
        ).fetchall()
    ]
    projects = [
        dict(r)
        for r in conn.execute(
            "SELECT id, name, repo_host, repo_full_name, created_at "
            "FROM projects WHERE org_id = ?",
            (org_id,),
        ).fetchall()
    ]
    org = conn.execute("SELECT * FROM organizations WHERE id = ?", (org_id,)).fetchone()
    return {
        "org": dict(org) if org is not None else None,
        "projects": projects,
        "reports": reports,
    }


def count_org(conn: sqlite3.Connection, org_id: str) -> DeletionResult:
    def _count(table: str) -> int:
        row = conn.execute(
            f"SELECT COUNT(*) AS n FROM {table} WHERE org_id = ?", (org_id,)
        ).fetchone()
        return int(row["n"])

    org_exists = conn.execute(
        "SELECT 1 FROM organizations WHERE id = ?", (org_id,)
    ).fetchone()
    return DeletionResult(
        reports=_count("uploaded_reports"),
        tokens=_count("api_tokens"),
        projects=_count("projects"),
        memberships=_count("memberships"),
        orgs=1 if org_exists else 0,
    )


def delete_org(conn: sqlite3.Connection, org_id: str) -> DeletionResult:
    """Irreversibly delete an org and all its data."""
    planned = count_org(conn, org_id)
    conn.execute("DELETE FROM uploaded_reports WHERE org_id = ?", (org_id,))
    conn.execute("DELETE FROM api_tokens WHERE org_id = ?", (org_id,))
    conn.execute("DELETE FROM projects WHERE org_id = ?", (org_id,))
    conn.execute("DELETE FROM memberships WHERE org_id = ?", (org_id,))
    conn.execute("DELETE FROM organizations WHERE id = ?", (org_id,))
    return planned
