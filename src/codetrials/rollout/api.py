# pyright: reportUnusedFunction=false, reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false, reportUnknownVariableType=false
"""AgentOps Rollout Intelligence exposed as a local/self-hostable HTTP service.

Collect evidence, fetch census/adoption/retention/cost/value/risk/policy-compliance/governance-gaps
/recommendations, run simulations, and fetch/verify rollout proofs. Optional bearer-token auth and
an in-memory rate limit. Responses carry only buckets, categories, decisions, reason codes, hashes,
and signatures — never source, paths, logs, prompts, names, or production data.
"""

from __future__ import annotations

import os
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse


def register_rollout_api(app: FastAPI, repo_root: Path, *, token: str | None = None) -> None:
    """Register v1 Rollout Intelligence JSON API endpoints on an existing app."""
    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_ROLLOUT_API_TOKEN")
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
        from codetrials.rollout.store import load_latest

        record = load_latest(root, name)
        return cast("dict[str, Any]", record) if isinstance(record, dict) else None

    def _load_or_404(name: str, detail: str) -> dict[str, Any]:
        record = _load(name)
        if record is None:
            raise HTTPException(status_code=404, detail=detail)
        return record

    @app.get("/api/rollout/v1/health")
    async def rollout_health() -> JSONResponse:
        return JSONResponse({"status": "ok"})

    @app.post("/api/rollout/v1/collect")
    async def rollout_collect(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.rollout.evidence import collect_evidence
        from codetrials.rollout.store import base_dir, init_layout, save_latest

        payload = cast("dict[str, Any]", await request.json())
        agentops_dir = base_dir(root).parent / "agentops"
        evidence = collect_evidence(
            root,
            agentops_dir=agentops_dir if agentops_dir.is_dir() else None,
            pr_history=payload.get("pr_history"),
            release_history=payload.get("release_history"),
            incident_history=payload.get("incident_history"),
        )
        init_layout(root)
        save_latest(root, "collected-evidence.json", evidence.to_dict())
        return JSONResponse({"collected_evidence": evidence.to_dict()})

    @app.get("/api/rollout/v1/census")
    async def rollout_census(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        return JSONResponse(_load_or_404("agent-census.json", "no census"))

    @app.get("/api/rollout/v1/adoption")
    async def rollout_adoption(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        return JSONResponse(_load_or_404("adoption.json", "no adoption analysis"))

    @app.get("/api/rollout/v1/retention")
    async def rollout_retention(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        return JSONResponse(_load_or_404("retention.json", "no retention analysis"))

    @app.get("/api/rollout/v1/cost")
    async def rollout_cost(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        return JSONResponse(_load_or_404("cost-analysis.json", "no cost analysis"))

    @app.get("/api/rollout/v1/value")
    async def rollout_value(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        return JSONResponse(_load_or_404("value-proxies.json", "no value analysis"))

    @app.get("/api/rollout/v1/risk")
    async def rollout_risk(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        return JSONResponse(_load_or_404("risk-analysis.json", "no risk analysis"))

    @app.get("/api/rollout/v1/policy-compliance")
    async def rollout_policy_compliance(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        return JSONResponse(_load_or_404("policy-compliance.json", "no compliance analysis"))

    @app.get("/api/rollout/v1/governance-gaps")
    async def rollout_governance_gaps(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        return JSONResponse(_load_or_404("governance-gaps.json", "no governance-gap analysis"))

    @app.post("/api/rollout/v1/simulate")
    async def rollout_simulate(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.rollout.evidence import load_collected_evidence
        from codetrials.rollout.simulator import simulate_rollout

        payload = cast("dict[str, Any]", await request.json())
        evidence = load_collected_evidence(root)
        if evidence is None:
            raise HTTPException(status_code=404, detail="no collected evidence")
        sim = simulate_rollout(
            evidence,
            action=str(payload.get("action", "expand_agent")),
            agent=str(payload.get("agent", "")),
            team=str(payload.get("team", "")),
            task_category=str(payload.get("task_category", "")),
        )
        return JSONResponse({"rollout_simulation": sim.to_dict()})

    @app.get("/api/rollout/v1/recommendations")
    async def rollout_recommendations(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        return JSONResponse(_load_or_404("rollout-recommendations.json", "no recommendations"))

    @app.get("/api/rollout/v1/proofs/{proof_id}")
    async def rollout_proof(
        proof_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        proof = _load("rollout-proof.json")
        if proof is None or (proof_id != "latest" and str(proof.get("proof_id")) != proof_id):
            raise HTTPException(status_code=404, detail="no proof")
        return JSONResponse(proof)

    @app.post("/api/rollout/v1/proofs/{proof_id}/verify")
    async def rollout_proof_verify(
        proof_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.rollout.proof import rollout_proof_from_dict, verify_rollout_proof

        try:
            payload = cast("dict[str, Any]", await request.json())
        except Exception:
            payload = {}
        if not payload:
            stored = _load("rollout-proof.json")
            if stored is None:
                raise HTTPException(status_code=404, detail="no proof")
            payload = stored
        verified = verify_rollout_proof(rollout_proof_from_dict(payload))
        return JSONResponse({"verified": verified})


def create_rollout_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    """Create a standalone Rollout Intelligence API app."""
    app = FastAPI(title="CodeTrials AgentOps Rollout Intelligence API", version="1.0.0")
    register_rollout_api(app, repo_root, token=token)
    return app
