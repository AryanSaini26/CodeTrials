# pyright: reportUnusedFunction=false, reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false, reportUnknownVariableType=false
"""Intelligence Network ingestion exposed as a local/self-hosted HTTP service.

Accepts only privacy-safe aggregate payloads, validates and rejects forbidden
data, stores aggregates, and returns a signed receipt. Optional bearer-token auth
guards contribution; read endpoints can be unauthenticated if configured. A simple
in-memory rate limit and a FastAPI-generated OpenAPI spec are included.
"""

from __future__ import annotations

import os
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

from codetrials.intelligence.ingestion import IngestionError, IntelligenceStore, current_schema

_RATE_LIMIT = 120
_WINDOW_SECONDS = 60


def create_intelligence_api(
    db_path: Path, *, token: str | None = None, repo_root: Path | None = None,
) -> FastAPI:
    store = IntelligenceStore(db_path)
    root = repo_root if repo_root is not None else db_path.parent
    auth_token = token if token is not None else os.environ.get("CODETRIALS_INTELLIGENCE_TOKEN")
    hits: dict[str, list[float]] = defaultdict(list)
    app = FastAPI(title="CodeTrials Intelligence API", version="1.0.0")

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

    @app.get("/api/intelligence/v1/health")
    async def health() -> JSONResponse:
        return JSONResponse({"status": "ok", "contributions": store.count()})

    @app.get("/api/intelligence/v1/schemas/current")
    async def schema() -> JSONResponse:
        return JSONResponse(current_schema())

    @app.post("/api/intelligence/v1/contributions")
    async def contribute(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        payload = cast("dict[str, Any]", await request.json())
        org_id = str(payload.get("org_id", "local"))
        try:
            if "contributions" in payload:
                receipts = store.ingest_bundle(payload, org_id=org_id)
                return JSONResponse(
                    {"accepted": len(receipts), "receipts": [r.to_dict() for r in receipts]}
                )
            receipt = store.ingest(payload, org_id=org_id)
            return JSONResponse(receipt.to_dict())
        except IngestionError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error

    @app.get("/api/intelligence/v1/contributions/{contribution_id}/status")
    async def status(contribution_id: str) -> JSONResponse:
        record = store.get_status(contribution_id)
        if record is None:
            raise HTTPException(status_code=404, detail="not found")
        return JSONResponse(record)

    @app.get("/api/intelligence/v1/advisories")
    async def advisories() -> JSONResponse:
        from codetrials.intelligence import load_advisories

        return JSONResponse([a.to_dict() for a in load_advisories(root)])

    @app.get("/api/intelligence/v1/advisories/{advisory_id}")
    async def advisory(advisory_id: str) -> JSONResponse:
        from codetrials.intelligence import get_advisory

        found = get_advisory(root, advisory_id)
        if found is None:
            raise HTTPException(status_code=404, detail="not found")
        return JSONResponse(found.to_dict())

    @app.get("/api/intelligence/v1/packs")
    async def packs() -> JSONResponse:
        from codetrials.intelligence import build_feed

        return JSONResponse([p.to_dict() for p in build_feed(root).packs])

    @app.get("/api/intelligence/v1/packs/{pack_id}")
    async def pack(pack_id: str) -> JSONResponse:
        from codetrials.intelligence import build_feed, get_pack

        found = get_pack(build_feed(root), pack_id)
        if found is None:
            raise HTTPException(status_code=404, detail="not found")
        return JSONResponse(found.to_dict())

    @app.get("/api/intelligence/v1/drift")
    async def drift() -> JSONResponse:
        from codetrials.intelligence import build_drift

        return JSONResponse([d.to_dict() for d in build_drift(store)])

    @app.post("/api/intelligence/v1/simulate")
    async def simulate(request: Request) -> JSONResponse:
        from codetrials.db import RunRepository
        from codetrials.intelligence import build_feed, get_pack, simulate_pack

        payload = cast("dict[str, Any]", await request.json())
        pack_id = str(payload.get("pack_id", ""))
        target = get_pack(build_feed(root), pack_id)
        if target is None:
            raise HTTPException(status_code=404, detail="no such pack")
        window = str(payload.get("window", "90d"))
        result = simulate_pack(RunRepository(root), target, window=window)
        return JSONResponse(result.to_dict())

    return app
