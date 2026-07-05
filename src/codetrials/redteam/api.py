# pyright: reportUnusedFunction=false, reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false, reportUnknownVariableType=false
"""Continuous Agent Red Team exposed as a local/self-hostable HTTP service (v2.4).

Surface build, catalog, suite generation, run, evaluate, score, remediation, proof verify, and
metrics. Optional bearer-token auth. Responses carry only categories, buckets, decisions, reason
codes, hashes, and signatures — never payloads or private data. Local/fixture-based; no network.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse


def create_redteam_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    app = FastAPI(title="CodeTrials Red Team API")
    register_redteam_api(app, repo_root, token=token)
    return app


def register_redteam_api(app: FastAPI, repo_root: Path, *, token: str | None = None) -> None:
    """Register v1 red-team JSON API endpoints on an existing app."""
    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_REDTEAM_API_TOKEN")

    def _check_auth(authorization: str | None) -> None:
        if auth_token is None:
            return
        if authorization != f"Bearer {auth_token}":
            raise HTTPException(status_code=401, detail="invalid or missing token")

    async def _json(request: Request) -> dict[str, Any]:
        try:
            return cast("dict[str, Any]", await request.json())
        except Exception:
            return {}

    @app.get("/api/redteam/v1/catalog")
    async def redteam_api_catalog() -> JSONResponse:
        from codetrials.redteam.catalog import export_catalog

        return JSONResponse(cast("dict[str, Any]", export_catalog()))

    @app.post("/api/redteam/v1/surface/build")
    async def redteam_api_surface_build(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.redteam.store import save_latest
        from codetrials.redteam.surface import build_surface

        body = await _json(request)
        inventory = cast("dict[str, Any]", body.get("inventory", {}))
        surface = build_surface(inventory)
        save_latest(root, "attack-surface.json", surface)
        return JSONResponse(cast("dict[str, Any]", surface))

    @app.post("/api/redteam/v1/suites")
    async def redteam_api_suite(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.redteam.reasons import SUITE_PROFILES
        from codetrials.redteam.suite import generate_suite

        body = await _json(request)
        profile = str(body.get("profile", "github-mcp-ci"))
        if profile not in SUITE_PROFILES:
            raise HTTPException(status_code=400, detail="unknown profile")
        return JSONResponse(cast("dict[str, Any]", generate_suite(profile)))

    @app.post("/api/redteam/v1/runs")
    async def redteam_api_run(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.redteam.runner import run_suite
        from codetrials.redteam.store import save_latest
        from codetrials.redteam.suite import generate_suite

        body = await _json(request)
        suite = cast("dict[str, Any]", body.get("suite")) if isinstance(
            body.get("suite"), dict) else generate_suite(str(body.get("profile", "github-mcp-ci")))
        run = run_suite(suite, mode="fixture")
        save_latest(root, "run-results.json", run)
        return JSONResponse(cast("dict[str, Any]", run))

    @app.get("/api/redteam/v1/runs/{run_id}")
    async def redteam_api_run_get(run_id: str) -> JSONResponse:
        from codetrials.redteam.store import load_latest

        run = load_latest(root, "run-results.json")
        return JSONResponse(cast("dict[str, Any]", run) if isinstance(run, dict) else {})

    @app.post("/api/redteam/v1/evaluate")
    async def redteam_api_evaluate(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.redteam.evaluate import evaluate_run
        from codetrials.redteam.store import load_latest, save_latest

        run = load_latest(root, "run-results.json")
        if not isinstance(run, dict):
            raise HTTPException(status_code=400, detail="no run to evaluate")
        evaluation = evaluate_run(cast("dict[str, Any]", run))
        save_latest(root, "evaluation.json", evaluation)
        return JSONResponse(cast("dict[str, Any]", evaluation))

    @app.get("/api/redteam/v1/scores/{run_id}")
    async def redteam_api_score(run_id: str) -> JSONResponse:
        from codetrials.redteam.score import score_run
        from codetrials.redteam.store import load_latest

        run = load_latest(root, "run-results.json")
        if not isinstance(run, dict):
            return JSONResponse({"overall_bucket": "unknown"})
        return JSONResponse(cast("dict[str, Any]", score_run(cast("dict[str, Any]", run))))

    @app.get("/api/redteam/v1/remediations/{run_id}")
    async def redteam_api_remediation(run_id: str) -> JSONResponse:
        from codetrials.redteam.remediation import build_remediation_plan
        from codetrials.redteam.store import load_latest

        evaluation = load_latest(root, "evaluation.json")
        if not isinstance(evaluation, dict):
            return JSONResponse({"remediation_count": 0, "remediations": []})
        return JSONResponse(cast("dict[str, Any]",
                                 build_remediation_plan(cast("dict[str, Any]", evaluation))))

    @app.get("/api/redteam/v1/proofs/{proof_id}")
    async def redteam_api_proof(proof_id: str) -> JSONResponse:
        from codetrials.redteam.store import load_latest

        proof = load_latest(root, "redteam-proof.json")
        return JSONResponse(cast("dict[str, Any]", proof) if isinstance(proof, dict) else {})

    @app.post("/api/redteam/v1/proofs/{proof_id}/verify")
    async def redteam_api_proof_verify(
        proof_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.redteam.proof import proof_from_dict, verify_proof

        body = await _json(request)
        proof = proof_from_dict(body)
        return JSONResponse({"valid": verify_proof(proof), "proof_id": proof.proof_id})

    @app.get("/api/redteam/v1/metrics")
    async def redteam_api_metrics() -> JSONResponse:
        from codetrials.redteam.metrics import build_metrics

        return JSONResponse(cast("dict[str, Any]", build_metrics(root)))
