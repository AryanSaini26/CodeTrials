"""FastAPI surface for local source-free AuditOps v4.6 summaries."""
# pyright: reportUnusedFunction=false

from __future__ import annotations

from pathlib import Path
from typing import cast

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse

from codetrials.auditops.dashboard import render_dashboard
from codetrials.auditops.surfaces import build_auditops_demo_summary


def create_app(repo_root: Path) -> FastAPI:
    """Create the local AuditOps API app."""

    app = FastAPI(title="CodeTrials AuditOps", version="4.6")

    @app.get("/api/auditops/v1")
    def summary() -> dict[str, object]:
        return build_auditops_demo_summary(repo_root)

    @app.get("/api/auditops/v1/{area}")
    def area(area: str) -> dict[str, object]:
        payload = build_auditops_demo_summary(repo_root)
        areas = cast("dict[str, object]", payload["areas"])
        if area not in areas:
            raise HTTPException(status_code=404, detail="unknown AuditOps area")
        value = areas[area]
        return cast("dict[str, object]", value) if isinstance(value, dict) else {"value": value}

    @app.get("/auditops", response_class=HTMLResponse)
    def dashboard() -> str:
        return render_dashboard(build_auditops_demo_summary(repo_root))

    return app
