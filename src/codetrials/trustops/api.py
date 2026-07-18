"""FastAPI surface for local TrustOps summaries."""
# pyright: reportUnusedFunction=false

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from codetrials.trustops.dashboard import render_dashboard
from codetrials.trustops.demo import run_demo
from codetrials.trustops.readiness import (
    overall_status,
    trustops_readiness,
    trustops_readiness_summary,
)
from codetrials.trustops.storage import TrustOpsWorkspace


def create_app(repo_root: Path) -> FastAPI:
    """Create the local source-free TrustOps API app."""

    app = FastAPI(title="CodeTrials TrustOps", version="4.5")

    @app.get("/trustops/status")
    def status() -> dict[str, object]:
        return TrustOpsWorkspace(repo_root).status().to_public_dict()

    @app.get("/trustops/readiness")
    def readiness() -> dict[str, object]:
        checks = trustops_readiness(repo_root)
        return {
            "schema_version": "4.5",
            "overall_mode": overall_status(repo_root, checks),
            "summary": trustops_readiness_summary(checks),
            "privacy": "source-free TrustOps readiness API response",
        }

    @app.get("/trustops/demo")
    def demo() -> dict[str, object]:
        return run_demo(repo_root, write_package=False)

    @app.get("/trustops/dashboard", response_class=HTMLResponse)
    def dashboard() -> str:
        return render_dashboard(run_demo(repo_root, write_package=False))

    return app
