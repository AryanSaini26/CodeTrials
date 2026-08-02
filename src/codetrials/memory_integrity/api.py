"""Local source-free FastAPI surface for v5.1 Memory Integrity."""
# pyright: reportUnusedFunction=false

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Header, HTTPException

from codetrials.memory_integrity.commercial import memory_security_offer
from codetrials.memory_integrity.pilot import memory_pilot_appliance
from codetrials.memory_integrity.readiness import memory_readiness
from codetrials.memory_integrity.verifier import verify_memory_payload

MEMORY_API_VERSION = "5.1"
MEMORY_API_AREAS: tuple[str, ...] = (
    "objects",
    "origins",
    "provenance",
    "authority",
    "temporal-validity",
    "causal-state",
    "writes",
    "retrieval",
    "context-packs",
    "transactions",
    "sharing",
    "monitoring",
    "repair",
    "forgetting",
    "influence",
    "backends",
    "benchmarks",
    "readiness",
)


def create_memory_integrity_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    app = FastAPI(title="CodeTrials Memory Integrity API", version=MEMORY_API_VERSION)
    register_memory_integrity_api(app, repo_root, token=token)
    return app


def register_memory_integrity_api(
    app: FastAPI, repo_root: Path, *, token: str | None = None
) -> None:
    @app.get("/api/memory/v1")
    async def index(authorization: str | None = Header(default=None)) -> dict[str, object]:
        _require_token(token, authorization)
        return {
            "api_version": MEMORY_API_VERSION,
            "areas": list(MEMORY_API_AREAS),
            "mode": "offline_first",
            "private_content_accepted": False,
        }

    @app.get("/api/memory/v1/readiness")
    async def readiness(authorization: str | None = Header(default=None)) -> dict[str, object]:
        _require_token(token, authorization)
        return memory_readiness(repo_root).model_dump(mode="json")

    @app.get("/api/memory/v1/pilot-appliance")
    async def pilot(authorization: str | None = Header(default=None)) -> dict[str, object]:
        _require_token(token, authorization)
        return memory_pilot_appliance()

    @app.get("/api/memory/v1/commercial-offer")
    async def offer(authorization: str | None = Header(default=None)) -> dict[str, object]:
        _require_token(token, authorization)
        return memory_security_offer()

    @app.get("/api/memory/v1/{area}")
    async def area(
        area: str, authorization: str | None = Header(default=None)
    ) -> dict[str, object]:
        _require_token(token, authorization)
        _require_area(area)
        return {"area": area, "status": "available", "mode": "offline_first"}

    @app.post("/api/memory/v1/{area}")
    async def operation(
        area: str, payload: dict[str, object], authorization: str | None = Header(default=None)
    ) -> dict[str, object]:
        _require_token(token, authorization)
        _require_area(area)
        result = verify_memory_payload(payload)
        return {
            "area": area,
            "verification": {
                "ok": result.ok,
                "artifact_type": result.artifact_type,
                "summary": result.summary,
                "details": list(result.details),
            },
        }


def _require_area(area: str) -> None:
    if area not in MEMORY_API_AREAS:
        raise HTTPException(status_code=404, detail="unknown Memory Integrity API area")


def _require_token(token: str | None, authorization: str | None) -> None:
    if token is not None and authorization != f"Bearer {token}":
        raise HTTPException(status_code=401, detail="missing or invalid bearer token")
