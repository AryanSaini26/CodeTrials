# pyright: reportUnusedFunction=false, reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false, reportUnknownVariableType=false
"""AppSec Digital Twin and Validation Lab exposed as a local/self-hostable HTTP service.

Create twins, discover surface, fetch routes/auth, generate and run validation campaigns,
fetch exploit graphs and proofs, and verify them. Optional bearer-token auth, an in-memory
rate limit, and an OpenAPI spec at ``/openapi.json``. Responses carry only categories,
hashes, buckets, decisions, and reason codes — never source, paths, or payloads.
"""

from __future__ import annotations

import os
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse


def create_appsec_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_APPSEC_TOKEN")
    hits: dict[str, list[float]] = defaultdict(list)
    app = FastAPI(title="CodeTrials AppSec Digital Twin API", version="1.0.0")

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

    @app.get("/api/appsec-twin/v1/health")
    async def health() -> JSONResponse:
        return JSONResponse({"status": "ok"})

    @app.post("/api/appsec-twin/v1/twins")
    async def create_twin(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.appsec_twin.compose import compose_twin

        return JSONResponse(compose_twin(root).to_public_dict())

    @app.get("/api/appsec-twin/v1/twins")
    async def list_twins() -> JSONResponse:
        from codetrials.appsec_twin.store import load_latest

        manifest = load_latest(root, "twin-manifest.json")
        return JSONResponse([manifest] if isinstance(manifest, dict) else [])

    @app.get("/api/appsec-twin/v1/twins/{twin_id}")
    async def get_twin(twin_id: str) -> JSONResponse:
        from codetrials.appsec_twin.store import load_latest

        manifest = load_latest(root, "twin-manifest.json")
        if not isinstance(manifest, dict):
            raise HTTPException(status_code=404, detail="no twin")
        return JSONResponse(cast("dict[str, Any]", manifest))

    @app.post("/api/appsec-twin/v1/twins/{twin_id}/discover")
    async def discover(
        twin_id: str, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.appsec_twin.auth import infer_auth_model
        from codetrials.appsec_twin.discover import discover_surface
        from codetrials.appsec_twin.store import init_layout, save_latest

        init_layout(root)
        surface = discover_surface(root)
        save_latest(root, "surface.json", surface.to_dict())
        save_latest(root, "auth-model.json", infer_auth_model(root).to_dict())
        return JSONResponse(surface.to_public_dict())

    @app.post("/api/validation/v1/campaigns")
    async def create_campaign(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.appsec_twin.store import load_latest, repo_ref_hash
        from codetrials.validation.campaign import generate_by_category
        from codetrials.validation.store import init_layout, save_record

        payload = cast("dict[str, Any]", await request.json())
        manifest = load_latest(root, "twin-manifest.json")
        twin_id = (str(manifest.get("twin_id", "")) if isinstance(manifest, dict)
                   else f"twin_{repo_ref_hash(root)[:12]}")
        campaign = generate_by_category(twin_id, str(payload.get("category", "idor")))
        init_layout(root)
        save_record(root, "campaigns", campaign.campaign_id, campaign.to_dict())
        return JSONResponse(campaign.to_dict())

    @app.get("/api/validation/v1/campaigns")
    async def list_campaigns() -> JSONResponse:
        from codetrials.validation.store import list_records

        return JSONResponse(cast("list[Any]", list_records(root, "campaigns")))

    @app.post("/api/validation/v1/campaigns/{campaign_id}/run")
    async def run_campaign_endpoint(
        campaign_id: str, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.validation.campaign import campaign_from_dict
        from codetrials.validation.runner import run_campaign
        from codetrials.validation.store import load_record, save_record

        record = load_record(root, "campaigns", campaign_id)
        if not isinstance(record, dict):
            raise HTTPException(status_code=404, detail="no such campaign")
        result = run_campaign(root, campaign_from_dict(cast("dict[str, Any]", record)))
        save_record(root, "runs", result.run_id, result.to_dict())
        return JSONResponse(result.to_dict())

    @app.get("/api/validation/v1/runs/{run_id}")
    async def get_run(run_id: str) -> JSONResponse:
        from codetrials.validation.store import load_record

        record = load_record(root, "runs", run_id)
        if not isinstance(record, dict):
            raise HTTPException(status_code=404, detail="no such run")
        return JSONResponse(cast("dict[str, Any]", record))

    @app.get("/api/validation/v1/runs/{run_id}/exploit-graph")
    async def get_exploit_graph(run_id: str) -> JSONResponse:
        from codetrials.validation.exploit_graph import build_exploit_graph
        from codetrials.validation.store import load_record

        record = load_record(root, "runs", run_id)
        if not isinstance(record, dict):
            raise HTTPException(status_code=404, detail="no such run")
        return JSONResponse(build_exploit_graph(cast("dict[str, Any]", record)).to_dict())

    @app.get("/api/validation/v1/runs/{run_id}/proof")
    async def get_proof(run_id: str) -> JSONResponse:
        from codetrials.validation.proof import (
            ValidationProofError,
            build_validation_proof,
            verify_validation_proof,
        )

        try:
            proof = build_validation_proof(root, run_id)
        except ValidationProofError as error:
            raise HTTPException(status_code=404, detail=str(error)) from error
        return JSONResponse({"verified": verify_validation_proof(proof), **proof.to_dict()})

    @app.post("/api/validation/v1/proofs/{run_id}/verify")
    async def verify_proof(run_id: str) -> JSONResponse:
        from codetrials.validation.proof import build_validation_proof, verify_validation_proof

        proof = build_validation_proof(root, run_id)
        return JSONResponse({"proof_id": proof.proof_id,
                             "verified": verify_validation_proof(proof),
                             "decision": proof.decision})

    @app.get("/api/validation/v1/metrics")
    async def metrics() -> JSONResponse:
        from codetrials.validation.metrics import compute_metrics

        return JSONResponse(compute_metrics(root))

    return app
