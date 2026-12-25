# pyright: reportUnusedFunction=false, reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false, reportUnknownVariableType=false
"""Agent Execution Kernel exposed as a local/self-hostable HTTP service.

Create cells, run commands, snapshot/rollback, fetch execution events and proofs, replay,
and list backends. Optional bearer-token auth, a simple in-memory rate limit, and a
FastAPI-generated OpenAPI spec at ``/openapi.json``. Responses carry only categories,
hashes, decisions, and reason codes — never raw paths, hosts, or secrets.
"""

from __future__ import annotations

import os
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

_RATE_LIMIT = 120
_WINDOW_SECONDS = 60


def create_kernel_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_KERNEL_TOKEN")
    hits: dict[str, list[float]] = defaultdict(list)
    app = FastAPI(title="CodeTrials Agent Execution Kernel API", version="1.0.0")

    def _check_auth(authorization: str | None) -> None:
        if auth_token is None:
            return
        if authorization != f"Bearer {auth_token}":
            raise HTTPException(status_code=401, detail="invalid or missing token")

    def _check_rate(request: Request) -> None:
        client = request.client.host if request.client else "local"
        now = time.monotonic()
        recent = [t for t in hits[client] if now - t < _WINDOW_SECONDS]
        if len(recent) >= _RATE_LIMIT:
            raise HTTPException(status_code=429, detail="rate limit exceeded")
        recent.append(now)
        hits[client] = recent

    @app.get("/api/kernel/v1/health")
    async def health() -> JSONResponse:
        return JSONResponse({"status": "ok"})

    @app.get("/api/kernel/v1/backends")
    async def backends() -> JSONResponse:
        from codetrials.kernel.backends import all_backend_availability

        return JSONResponse([a.to_dict() for a in all_backend_availability()])

    @app.post("/api/kernel/v1/cells")
    async def create_cell(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.kernel.runner import create_execution_cell

        payload = cast("dict[str, Any]", await request.json())
        backend = str(payload.get("backend", "local-sim"))
        cell = create_execution_cell(
            root, backend=backend,
            risk_tolerance=str(payload.get("risk_tolerance", "startup")),
            intent=str(payload.get("intent", "")),
            runtime_session_id=str(payload.get("session", "adhoc")),
        )
        return JSONResponse(cell.to_public_dict())

    @app.get("/api/kernel/v1/cells")
    async def list_cells_endpoint() -> JSONResponse:
        from codetrials.kernel import list_cells

        return JSONResponse([c.to_public_dict() for c in list_cells(root)])

    @app.get("/api/kernel/v1/cells/{cell_id}")
    async def get_cell(cell_id: str) -> JSONResponse:
        from codetrials.kernel.store import load_cell

        cell = load_cell(root, cell_id)
        if cell is None:
            raise HTTPException(status_code=404, detail="no such cell")
        return JSONResponse(cell.to_public_dict())

    @app.post("/api/kernel/v1/cells/{cell_id}/run")
    async def run_in_cell_endpoint(
        cell_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.kernel.runner import KernelRunError, run_in_cell

        payload = cast("dict[str, Any]", await request.json())
        command = str(payload.get("command", ""))
        try:
            outcome = run_in_cell(root, cell_id, command, intent=str(payload.get("intent", "")))
        except KernelRunError as error:
            raise HTTPException(status_code=404, detail=str(error)) from error
        return JSONResponse(outcome.result.to_dict())

    @app.post("/api/kernel/v1/cells/{cell_id}/snapshot")
    async def snapshot_endpoint(
        cell_id: str, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.kernel.snapshot import create_snapshot

        return JSONResponse(create_snapshot(root, cell_id).to_dict())

    @app.post("/api/kernel/v1/cells/{cell_id}/rollback")
    async def rollback_endpoint(
        cell_id: str, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.kernel.snapshot import RollbackError, rollback

        try:
            snapshot = rollback(root, cell_id, confirm=True)
        except RollbackError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return JSONResponse(snapshot.to_dict())

    @app.get("/api/kernel/v1/executions/{cell_id}")
    async def execution_endpoint(cell_id: str) -> JSONResponse:
        from codetrials.kernel.manifest import build_manifest

        return JSONResponse(build_manifest(root, cell_id).to_dict())

    @app.get("/api/kernel/v1/executions/{cell_id}/events")
    async def events_endpoint(cell_id: str) -> JSONResponse:
        from codetrials.kernel.egress_broker import build_egress_report
        from codetrials.kernel.fs_broker import build_filesystem_report
        from codetrials.kernel.process_broker import build_process_report
        from codetrials.kernel.secret_broker import build_secret_report

        return JSONResponse({
            "filesystem": build_filesystem_report(root, cell_id).to_public_dict(),
            "egress": build_egress_report(root, cell_id).to_public_dict(),
            "processes": build_process_report(root, cell_id).to_public_dict(),
            "secrets": build_secret_report(root, cell_id).to_public_dict(),
        })

    @app.get("/api/kernel/v1/executions/{cell_id}/proof")
    async def proof_endpoint(cell_id: str) -> JSONResponse:
        from codetrials.kernel.proof import build_kernel_proof, verify_kernel_proof

        proof = build_kernel_proof(root, cell_id)
        return JSONResponse({"verified": verify_kernel_proof(proof), **proof.to_dict()})

    @app.post("/api/kernel/v1/executions/{cell_id}/replay")
    async def replay_endpoint(cell_id: str) -> JSONResponse:
        from codetrials.kernel.replay import replay_cell

        return JSONResponse(replay_cell(root, cell_id).to_dict())

    @app.get("/api/kernel/v1/metrics")
    async def metrics_endpoint() -> JSONResponse:
        from codetrials.kernel import latest_cell_id
        from codetrials.kernel.metrics import build_metrics

        cell_id = latest_cell_id(root)
        if cell_id is None:
            return JSONResponse({"cells": 0})
        return JSONResponse(build_metrics(root, cell_id))

    return app
