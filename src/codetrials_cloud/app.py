# pyright: reportUnusedFunction=false
"""Minimal hosted backend that receives and serves redacted CodeTrials reports."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse

from codetrials_cloud.auth import create_token, token_is_valid, token_org
from codetrials_cloud.db import connect, initialize
from codetrials_cloud.tenancy import (
    create_org,
    create_project,
    list_orgs,
    list_projects,
)


def app_factory() -> FastAPI:
    """Factory for ``uvicorn ... --factory`` using the env-configured DB path."""
    import os

    return create_cloud_app(Path(os.environ.get("CODETRIALS_CLOUD_DB", "/data/cloud.db")))


def create_cloud_app(db_path: Path) -> FastAPI:
    initialize(db_path)
    app = FastAPI(title="CodeTrials Cloud", docs_url=None, redoc_url=None)

    @app.get("/api/v1/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/api/v1/tokens")
    def create_api_token() -> dict[str, str]:
        with connect(db_path) as connection:
            token = create_token(connection, name="cli")
        return {"token": token}

    @app.post("/api/v1/orgs")
    async def create_organization(request: Request) -> JSONResponse:
        payload = cast("dict[str, Any]", await request.json())
        name = str(payload.get("name", "")).strip()
        if not name:
            raise HTTPException(status_code=422, detail="name is required")
        with connect(db_path) as connection:
            org = create_org(connection, name)
            token = create_token(connection, name="org-owner", org_id=org["id"])
        return JSONResponse({**org, "token": token})

    @app.get("/api/v1/orgs")
    def get_orgs() -> dict[str, object]:
        with connect(db_path) as connection:
            return {"orgs": list_orgs(connection)}

    @app.get("/api/v1/me")
    def me(authorization: str | None = Header(default=None)) -> dict[str, object]:
        org = _org_of(db_path, authorization)
        return {"org_id": org, "authenticated": org is not None}

    @app.post("/api/v1/projects")
    async def create_proj(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        org = _org_of(db_path, authorization)
        if org is None:
            raise HTTPException(status_code=401, detail="org token required")
        payload = cast("dict[str, Any]", await request.json())
        name = str(payload.get("name", "")).strip()
        if not name:
            raise HTTPException(status_code=422, detail="name is required")
        with connect(db_path) as connection:
            project = create_project(
                connection,
                org,
                name,
                repo_host=_opt(payload.get("repo_host")),
                repo_full_name=_opt(payload.get("repo_full_name")),
            )
        return JSONResponse(project)

    @app.get("/api/v1/projects")
    def get_projects(authorization: str | None = Header(default=None)) -> dict[str, object]:
        org = _org_of(db_path, authorization)
        if org is None:
            raise HTTPException(status_code=401, detail="org token required")
        with connect(db_path) as connection:
            return {"projects": list_projects(connection, org)}

    @app.get("/api/v1/reports")
    def list_reports(authorization: str | None = Header(default=None)) -> dict[str, object]:
        org = _org_of(db_path, authorization)
        if org is None:
            raise HTTPException(status_code=401, detail="org token required")
        with connect(db_path) as connection:
            rows = connection.execute(
                "SELECT id, title, visibility, project_id, created_at "
                "FROM uploaded_reports WHERE org_id = ? ORDER BY created_at DESC",
                (org,),
            ).fetchall()
        return {
            "reports": [
                {
                    "id": str(r["id"]),
                    "title": str(r["title"]),
                    "visibility": str(r["visibility"]),
                    "project_id": r["project_id"],
                    "created_at": str(r["created_at"]),
                }
                for r in rows
            ]
        }

    @app.post("/api/v1/reports")
    async def create_report(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        org = _org_of(db_path, authorization)
        if org is None:
            raise HTTPException(status_code=401, detail="org token required")
        payload = cast("dict[str, Any]", await request.json())
        visibility = str(payload.get("visibility", "private"))
        summary = payload.get("summary", {})
        with connect(db_path) as connection:
            report_id = f"rep-{uuid.uuid4().hex[:12]}"
            slug = f"r-{uuid.uuid4().hex[:8]}" if visibility == "public" else None
            connection.execute(
                "INSERT INTO uploaded_reports "
                "(id, org_id, project_id, user_id, visibility, title, suite_run_id, "
                "created_at, summary_json, evidence_manifest_json, public_slug) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    report_id,
                    org,
                    _opt(payload.get("project_id")),
                    None,
                    visibility,
                    _title(summary),
                    str(payload.get("suite_run_id", "")),
                    datetime.now(UTC).isoformat(),
                    json.dumps(payload),
                    json.dumps(payload.get("evidence_manifest")),
                    slug,
                ),
            )
        return JSONResponse({"id": report_id, "visibility": visibility, "public_slug": slug})

    @app.post("/api/v1/uploads")
    async def create_upload(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        payload = cast("dict[str, Any]", await request.json())
        visibility = str(payload.get("visibility", "private"))
        with connect(db_path) as connection:
            if visibility == "private" and not _authorized(connection, authorization):
                raise HTTPException(status_code=401, detail="token required for private upload")
            report_id = f"rep-{uuid.uuid4().hex[:12]}"
            slug = f"r-{uuid.uuid4().hex[:8]}" if visibility == "public" else None
            summary = payload.get("summary", {})
            title = _title(summary)
            connection.execute(
                "INSERT INTO uploaded_reports "
                "(id, user_id, visibility, title, suite_run_id, created_at, summary_json, "
                "evidence_manifest_json, public_slug) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    report_id,
                    None,
                    visibility,
                    title,
                    str(payload.get("suite_run_id", "")),
                    datetime.now(UTC).isoformat(),
                    json.dumps(payload),
                    json.dumps(payload.get("evidence_manifest")),
                    slug,
                ),
            )
        return JSONResponse({"id": report_id, "visibility": visibility, "public_slug": slug})

    @app.get("/api/v1/reports/{report_id}")
    def get_report(report_id: str) -> dict[str, object]:
        record = _load(db_path, report_id)
        if record is None:
            raise HTTPException(status_code=404, detail="report not found")
        return json.loads(record["summary_json"])

    @app.get("/api/v1/reports/{report_id}/summary")
    def get_report_summary(report_id: str) -> dict[str, object]:
        record = _load(db_path, report_id)
        if record is None:
            raise HTTPException(status_code=404, detail="report not found")
        body = cast("dict[str, object]", json.loads(record["summary_json"]))
        summary = body.get("summary", {})
        return cast("dict[str, object]", summary if isinstance(summary, dict) else {})

    @app.post("/api/v1/leads")
    async def create_lead(request: Request) -> JSONResponse:
        payload = cast("dict[str, Any]", await request.json())
        email = str(payload.get("email", "")).strip()
        if not email:
            raise HTTPException(status_code=422, detail="email is required")
        lead_id = f"lead-{uuid.uuid4().hex[:12]}"
        with connect(db_path) as connection:
            connection.execute(
                "INSERT INTO leads (id, name, email, company, repo_hosting, agents_used, "
                "team_size, interest, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    lead_id,
                    str(payload.get("name", "")),
                    email,
                    str(payload.get("company", "")),
                    str(payload.get("repo_hosting", "")),
                    str(payload.get("agents_used", "")),
                    str(payload.get("team_size", "")),
                    str(payload.get("interest", "")),
                    datetime.now(UTC).isoformat(),
                ),
            )
        return JSONResponse({"id": lead_id, "status": "received"})

    @app.get("/api/v1/public/reports/{slug}", response_class=HTMLResponse)
    def get_public_report(slug: str) -> HTMLResponse:
        with connect(db_path) as connection:
            row = connection.execute(
                "SELECT * FROM uploaded_reports WHERE public_slug = ? AND visibility = 'public'",
                (slug,),
            ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="public report not found")
        body = cast("dict[str, object]", json.loads(row["summary_json"]))
        return HTMLResponse(_render_report(str(row["title"]), body))

    return app


def _org_of(db_path: Path, authorization: str | None) -> str | None:
    if not authorization or not authorization.startswith("Bearer "):
        return None
    token = authorization.removeprefix("Bearer ").strip()
    with connect(db_path) as connection:
        return token_org(connection, token)


def _opt(value: object) -> str | None:
    return None if value is None else str(value)


def _authorized(connection: object, authorization: str | None) -> bool:
    if not authorization or not authorization.startswith("Bearer "):
        return False
    token = authorization.removeprefix("Bearer ").strip()
    import sqlite3

    return token_is_valid(cast("sqlite3.Connection", connection), token)


def _load(db_path: Path, report_id: str) -> Any:
    with connect(db_path) as connection:
        return connection.execute(
            "SELECT * FROM uploaded_reports WHERE id = ?", (report_id,)
        ).fetchone()


def _title(summary: object) -> str:
    if isinstance(summary, dict):
        name = cast("dict[str, object]", summary).get("suite_name")
        if isinstance(name, str):
            return f"{name} report"
    return "CodeTrials report"


def _render_report(title: str, body: dict[str, object]) -> str:
    summary = body.get("summary", {})
    rows = ""
    if isinstance(summary, dict):
        agents = cast("dict[str, object]", summary).get("agents", [])
        if isinstance(agents, list):
            for agent in cast("list[object]", agents):
                if not isinstance(agent, dict):
                    continue
                item = cast("dict[str, object]", agent)
                rows += (
                    f"<tr><td>{item.get('rank')}</td><td>{item.get('agent_name')}</td>"
                    f"<td>{item.get('pass_rate')}</td><td>{item.get('verdict')}</td></tr>"
                )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<title>{title}</title>"
        "<style>body{font:16px system-ui;max-width:900px;margin:auto;padding:2rem}"
        "table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #ccc;"
        "padding:.5rem;text-align:left}</style></head><body>"
        f"<h1>{title}</h1><p>Published via CodeTrials Cloud. Summary only — no source code.</p>"
        "<table><thead><tr><th>Rank</th><th>Agent</th><th>Pass rate</th><th>Verdict</th>"
        f"</tr></thead><tbody>{rows}</tbody></table></body></html>"
    )
