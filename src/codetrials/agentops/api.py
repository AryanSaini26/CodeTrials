# pyright: reportUnusedFunction=false, reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false, reportUnknownVariableType=false
"""AgentOps Control Plane exposed as a local/self-hostable HTTP service.

Mine and classify tasks, register agents, run benchmarks, build the trust model, route tasks, run
shadow decisions, evaluate traces, generate interventions, and fetch/verify proofs. Optional
bearer-token auth and an in-memory rate limit. Responses carry only categories, buckets, decisions,
reason codes, hashes, and signatures — never source, paths, logs, prompts, or production data.
"""

from __future__ import annotations

import os
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse


def register_agentops_api(app: FastAPI, repo_root: Path, *, token: str | None = None) -> None:
    """Register v1 AgentOps JSON API endpoints on an existing app."""
    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_AGENTOPS_API_TOKEN")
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
        from codetrials.agentops.store import load_latest

        record = load_latest(root, name)
        return cast("dict[str, Any]", record) if isinstance(record, dict) else None

    @app.get("/api/agentops/v1/health")
    async def agentops_health() -> JSONResponse:
        return JSONResponse({"status": "ok"})

    @app.post("/api/agentops/v1/tasks/mine")
    async def agentops_api_mine(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.agentops.classify import extract_signals
        from codetrials.agentops.task import build_task

        payload = cast("dict[str, Any]", await request.json())
        paths = tuple(str(p) for p in payload.get("files", []))
        signals = extract_signals(paths, title=str(payload.get("title", "")),
                                  labels=tuple(str(x) for x in payload.get("labels", [])))
        task = build_task(source="fixture", intent_material=str(payload.get("title", "task")),
                          repo_ref_hash="api", signals=signals)
        return JSONResponse({"task": task.to_dict()})

    @app.post("/api/agentops/v1/tasks/classify")
    async def agentops_api_classify(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.agentops.classify import classify_task
        from codetrials.agentops.task import task_from_dict

        payload = cast("dict[str, Any]", await request.json())
        task = classify_task(task_from_dict(payload))
        return JSONResponse({"task": task.to_dict()})

    @app.get("/api/agentops/v1/agents")
    async def agentops_api_agents(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        return JSONResponse(_load("agents.json") or {"agents": []})

    @app.get("/api/agentops/v1/trust")
    async def agentops_api_trust(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        model = _load("trust-model.json")
        if model is None:
            raise HTTPException(status_code=404, detail="no trust model")
        return JSONResponse(model)

    @app.post("/api/agentops/v1/route")
    async def agentops_api_route(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.agentops.router import route_task
        from codetrials.agentops.routing_policy import compile_policy, load_policy
        from codetrials.agentops.store import latest_text
        from codetrials.agentops.task import task_from_dict
        from codetrials.agentops.trust import trust_model_from_dict

        payload = cast("dict[str, Any]", await request.json())
        policy_text = latest_text(root, "routing-policy.yaml")
        model_raw = _load("trust-model.json")
        model = trust_model_from_dict(model_raw) if model_raw else None
        if policy_text is not None:
            policy = load_policy(policy_text)
        elif model is not None:
            policy = compile_policy(model)
        else:
            raise HTTPException(status_code=404, detail="no routing policy or trust model")
        decision = route_task(task_from_dict(payload), policy, trust_model=model)
        return JSONResponse({"routing_decision": decision.to_dict()})

    @app.post("/api/agentops/v1/monitor/evaluate")
    async def agentops_api_monitor(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.agentops.monitor import evaluate_monitor
        from codetrials.agentops.traces import features_from_dict

        payload = cast("dict[str, Any]", await request.json())
        mode = str(payload.get("mode", "enforce"))
        features = features_from_dict(cast("dict[str, object]", payload.get("features", payload)))
        result = evaluate_monitor(features, mode=mode)
        return JSONResponse({"monitor_result": result.to_dict()})

    @app.post("/api/agentops/v1/intervention")
    async def agentops_api_intervention(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.agentops.intervention import build_intervention
        from codetrials.agentops.monitor import monitor_from_dict

        payload = cast("dict[str, Any]", await request.json())
        intervention = build_intervention(monitor_from_dict(payload))
        return JSONResponse({"intervention": intervention.to_dict()})

    @app.get("/api/agentops/v1/proofs/latest")
    async def agentops_api_proof(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        proof = _load("agentops-proof.json")
        if proof is None:
            raise HTTPException(status_code=404, detail="no proof")
        return JSONResponse(proof)

    @app.post("/api/agentops/v1/proofs/verify")
    async def agentops_api_proof_verify(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.agentops.proof import proof_from_dict, verify_agentops_proof

        payload = cast("dict[str, Any]", await request.json())
        verified = verify_agentops_proof(proof_from_dict(payload))
        return JSONResponse({"verified": verified})

    @app.get("/api/agentops/v1/metrics")
    async def agentops_api_metrics(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.agentops.metrics import compute_metrics

        return JSONResponse(compute_metrics(root))


def create_agentops_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    """Create a standalone AgentOps API app."""
    app = FastAPI(title="CodeTrials AgentOps API", version="1.0.0")
    register_agentops_api(app, repo_root, token=token)
    return app
