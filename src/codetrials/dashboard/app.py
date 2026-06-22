# pyright: reportUnusedFunction=false
"""FastAPI application for browsing local CodeTrials history."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.templating import Jinja2Templates

from codetrials.db import RunRepository

_TEMPLATES = Jinja2Templates(directory=Path(__file__).parent / "templates")


def create_dashboard(repo_root: Path) -> FastAPI:
    root = repo_root.resolve()
    history = RunRepository(root)
    artifacts_root = (root / ".codetrials" / "runs").resolve()
    app = FastAPI(title="CodeTrials", docs_url=None, redoc_url=None)

    @app.get("/", response_class=HTMLResponse)
    def index(request: Request) -> HTMLResponse:
        return _TEMPLATES.TemplateResponse(
            request=request,
            name="index.html",
            context={"runs": history.list_suite_runs(100)},
        )

    @app.get("/runs/{suite_run_id}", response_class=HTMLResponse)
    def suite_run(request: Request, suite_run_id: str) -> HTMLResponse:
        suite = history.get_suite_run(suite_run_id)
        if suite is None:
            raise HTTPException(status_code=404, detail="Suite run not found")
        return _TEMPLATES.TemplateResponse(
            request=request,
            name="suite_run.html",
            context={"suite": suite, "agent_runs": history.list_agent_runs(suite.id)},
        )

    @app.get("/agent-runs/{run_id}", response_class=HTMLResponse)
    def agent_run(request: Request, run_id: str) -> HTMLResponse:
        agent = history.get_agent_run(run_id)
        if agent is None:
            raise HTTPException(status_code=404, detail="Agent run not found")
        return _TEMPLATES.TemplateResponse(
            request=request,
            name="agent_run.html",
            context={"agent": agent},
        )

    @app.get("/artifacts/{artifact_path:path}")
    def artifact(artifact_path: str) -> FileResponse:
        candidate = (artifacts_root / artifact_path).resolve()
        if not candidate.is_relative_to(artifacts_root) or not candidate.is_file():
            raise HTTPException(status_code=404, detail="Artifact not found")
        return FileResponse(candidate)

    return app
