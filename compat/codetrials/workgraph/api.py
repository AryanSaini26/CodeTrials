# pyright: reportUnusedFunction=false, reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false, reportUnknownVariableType=false
"""Agentic WorkGraph exposed as a local/self-hostable HTTP service (Phase 32).

Create requirements, analyze impact, compile/simulate/route/run/verify/integrate graphs, run the
release gate, and fetch/verify WorkGraph proofs. Optional bearer-token auth and an in-memory rate
limit. Responses carry only categories, buckets, decisions, reason codes, hashes, and signatures.
Running a graph via the API is fixture-mode only (never enforce).
"""

from __future__ import annotations

import os
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse


def register_workgraph_api(app: FastAPI, repo_root: Path, *, token: str | None = None) -> None:
    """Register v1 WorkGraph JSON API endpoints on an existing app."""
    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_WORKGRAPH_API_TOKEN")
    hits: dict[str, list[float]] = defaultdict(list)

    def _check_auth(authorization: str | None) -> None:
        if auth_token is None:
            return
        if authorization != f"Bearer {auth_token}":
            raise HTTPException(status_code=401, detail="invalid or missing token")

    def _check_rate(request: Request) -> None:
        client = request.client.host if request.client else "local"
        now = time.monotonic()
        recent = [t for t in hits[client] if now - t < 60]
        if len(recent) >= 120:
            raise HTTPException(status_code=429, detail="rate limit exceeded")
        recent.append(now)
        hits[client] = recent

    def _load(name: str) -> dict[str, Any] | None:
        from codetrials.workgraph.store import load_latest

        record = load_latest(root, name)
        return cast("dict[str, Any]", record) if isinstance(record, dict) else None

    def _load_or_404(name: str, detail: str) -> dict[str, Any]:
        record = _load(name)
        if record is None:
            raise HTTPException(status_code=404, detail=detail)
        return record

    @app.get("/api/workgraph/v1/health")
    async def workgraph_health() -> JSONResponse:
        return JSONResponse({"status": "ok"})

    @app.post("/api/workgraph/v1/requirements")
    async def workgraph_requirement(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.workgraph.requirement import build_requirement

        payload = cast("dict[str, Any]", await request.json())
        requirement = build_requirement(str(payload.get("text", "")),
                                        source=str(payload.get("source", "text")))
        return JSONResponse({"requirement": requirement.to_dict()})

    @app.post("/api/workgraph/v1/impact")
    async def workgraph_impact(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.workgraph.impact import analyze_impact
        from codetrials.workgraph.requirement import requirement_from_dict

        payload = cast("dict[str, Any]", await request.json())
        impact = analyze_impact(requirement_from_dict(payload))
        return JSONResponse({"impact_analysis": impact.to_dict()})

    @app.post("/api/workgraph/v1/compile")
    async def workgraph_compile(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.workgraph.pipeline import compile_from_text

        payload = cast("dict[str, Any]", await request.json())
        _requirement, graph = compile_from_text(str(payload.get("text", "")),
                                                source=str(payload.get("source", "text")))
        return JSONResponse({"workgraph": graph.to_dict()})

    @app.get("/api/workgraph/v1/graphs/{graph_id}")
    async def workgraph_graph(
        graph_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        graph = _load("workgraph.json")
        if graph is None or (graph_id != "latest" and str(graph.get("workgraph_id")) != graph_id):
            raise HTTPException(status_code=404, detail="no workgraph")
        return JSONResponse(graph)

    async def _run_pipeline() -> dict[str, Any]:
        from codetrials.workgraph.graph import workgraph_from_dict
        from codetrials.workgraph.pipeline import run_pipeline
        from codetrials.workgraph.requirement import requirement_from_dict

        req = _load_or_404("requirement.json", "no requirement")
        graph_raw = _load_or_404("workgraph.json", "no workgraph")
        artifacts = run_pipeline(requirement_from_dict(req), workgraph_from_dict(graph_raw),
                                 repo_root=root)
        return cast("dict[str, Any]", {"artifacts": artifacts})

    @app.post("/api/workgraph/v1/graphs/{graph_id}/simulate")
    async def workgraph_simulate(
        graph_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.workgraph.graph import workgraph_from_dict
        from codetrials.workgraph.simulate import simulate_workgraph

        graph_raw = _load_or_404("workgraph.json", "no workgraph")
        sim = simulate_workgraph(workgraph_from_dict(graph_raw))
        return JSONResponse({"simulation": sim.to_dict()})

    @app.post("/api/workgraph/v1/graphs/{graph_id}/route")
    async def workgraph_route(
        graph_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.workgraph.graph import workgraph_from_dict
        from codetrials.workgraph.routing import route_workgraph

        graph_raw = _load_or_404("workgraph.json", "no workgraph")
        routing = route_workgraph(workgraph_from_dict(graph_raw), root)
        return JSONResponse({"node_routing": routing.to_dict()})

    @app.post("/api/workgraph/v1/graphs/{graph_id}/run")
    async def workgraph_run(
        graph_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        result = await _run_pipeline()
        artifacts = result["artifacts"]
        return JSONResponse({"run": artifacts.run, "graph_status": artifacts.graph_status})

    @app.post("/api/workgraph/v1/graphs/{graph_id}/verify")
    async def workgraph_verify(
        graph_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        result = await _run_pipeline()
        return JSONResponse({"node_verification": result["artifacts"].node_verification})

    @app.post("/api/workgraph/v1/graphs/{graph_id}/integrate")
    async def workgraph_integrate(
        graph_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        result = await _run_pipeline()
        return JSONResponse(
            {"integration_verification": result["artifacts"].integration_verification})

    @app.post("/api/workgraph/v1/graphs/{graph_id}/release-gate")
    async def workgraph_release_gate(
        graph_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        result = await _run_pipeline()
        return JSONResponse({"release_gate": result["artifacts"].release_gate})

    @app.get("/api/workgraph/v1/graphs/{graph_id}/proof")
    async def workgraph_proof(
        graph_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        return JSONResponse(_load_or_404("workgraph-proof.json", "no proof"))

    @app.post("/api/workgraph/v1/proofs/{proof_id}/verify")
    async def workgraph_proof_verify(
        proof_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.workgraph.proof import verify_workgraph_proof, workgraph_proof_from_dict

        try:
            payload = cast("dict[str, Any]", await request.json())
        except Exception:
            payload = {}
        if not payload:
            payload = _load_or_404("workgraph-proof.json", "no proof")
        verified = verify_workgraph_proof(workgraph_proof_from_dict(payload))
        return JSONResponse({"verified": verified})

    @app.get("/api/workgraph/v1/playbooks")
    async def workgraph_playbooks(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.workgraph.playbook import list_playbooks

        return JSONResponse({"playbooks": [p.to_dict() for p in list_playbooks(root)]})

    @app.post("/api/workgraph/v1/playbooks")
    async def workgraph_playbook_compile(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.workgraph.graph import workgraph_from_dict
        from codetrials.workgraph.pipeline import run_pipeline
        from codetrials.workgraph.playbook import PlaybookError, compile_playbook
        from codetrials.workgraph.requirement import requirement_from_dict

        req = _load_or_404("requirement.json", "no requirement")
        graph_raw = _load_or_404("workgraph.json", "no workgraph")
        artifacts = run_pipeline(requirement_from_dict(req), workgraph_from_dict(graph_raw))
        try:
            playbook = compile_playbook(artifacts)
        except PlaybookError as error:
            raise HTTPException(status_code=409, detail=str(error)) from error
        return JSONResponse({"playbook": playbook.to_dict()})

    @app.get("/api/workgraph/v1/metrics")
    async def workgraph_metrics(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.workgraph.metrics import compute_metrics

        return JSONResponse(compute_metrics(root))


def create_workgraph_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    """Create a standalone WorkGraph API app."""
    app = FastAPI(title="CodeTrials Agentic WorkGraph API", version="1.0.0")
    register_workgraph_api(app, repo_root, token=token)
    return app
