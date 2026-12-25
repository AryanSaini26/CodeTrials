"""Local, source-free FastAPI surface for Operational Twin v5.0."""
# pyright: reportUnusedFunction=false

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Header, HTTPException

from codetrials.twin.commercial import recommended_verification_pilot
from codetrials.twin.pilot import twin_pilot_appliance
from codetrials.twin.readiness import (
    overall_status,
    readiness_summary,
    twin_readiness,
)
from codetrials.twin.verifier import verify_twin_payload

TWIN_API_VERSION = "5.0"
TWIN_API_AREAS: tuple[str, ...] = (
    "models",
    "snapshots",
    "participants",
    "transitions",
    "properties",
    "assumptions",
    "abstractions",
    "verification-runs",
    "simulations",
    "counterexamples",
    "suggestions",
    "envelopes",
    "gates",
    "traces",
    "conformance",
    "calibration",
    "readiness",
)


def create_twin_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    app = FastAPI(title="CodeTrials Operational Twin API", version=TWIN_API_VERSION)
    register_twin_api(app, repo_root, token=token)
    return app


def register_twin_api(
    app: FastAPI,
    repo_root: Path,
    *,
    token: str | None = None,
) -> None:
    @app.get("/api/twin/v1")
    async def index(
        authorization: str | None = Header(default=None),
    ) -> dict[str, object]:
        _require_token(token, authorization)
        return {
            "api_version": TWIN_API_VERSION,
            "areas": list(TWIN_API_AREAS),
            "mode": "offline_first",
            "external_mutations": "disabled_by_default",
        }

    @app.get("/api/twin/v1/readiness")
    async def readiness(
        authorization: str | None = Header(default=None),
    ) -> dict[str, object]:
        _require_token(token, authorization)
        checks = twin_readiness(repo_root)
        return {
            "status": overall_status(repo_root, checks),
            "summary": readiness_summary(checks),
            "checks": [check.to_public_dict() for check in checks],
        }

    @app.get("/api/twin/v1/pilot-appliance")
    async def pilot(
        authorization: str | None = Header(default=None),
    ) -> dict[str, object]:
        _require_token(token, authorization)
        return twin_pilot_appliance()

    @app.get("/api/twin/v1/commercial-offer")
    async def offer(
        authorization: str | None = Header(default=None),
    ) -> dict[str, object]:
        _require_token(token, authorization)
        return recommended_verification_pilot().model_dump(mode="json")

    @app.get("/api/twin/v1/{area}")
    async def area(
        area: str,
        authorization: str | None = Header(default=None),
    ) -> dict[str, object]:
        _require_token(token, authorization)
        _require_area(area)
        return _projection(area)

    @app.post("/api/twin/v1/{area}")
    async def operation(
        area: str,
        payload: dict[str, object],
        authorization: str | None = Header(default=None),
    ) -> dict[str, object]:
        _require_token(token, authorization)
        _require_area(area)
        result = verify_twin_payload(payload)
        return {
            "area": area,
            "verification": {
                "ok": result.ok,
                "artifact_type": result.artifact_type,
                "summary": result.summary,
                "details": list(result.details),
            },
        }


def _projection(area: str) -> dict[str, object]:
    return {
        "area": area,
        "status": "available",
        "mode": "offline_first",
        "external_mutations": "disabled_by_default",
    }


def _require_area(area: str) -> None:
    if area not in TWIN_API_AREAS:
        raise HTTPException(status_code=404, detail="unknown Twin API area")


def _require_token(token: str | None, authorization: str | None) -> None:
    if token is not None and authorization != f"Bearer {token}":
        raise HTTPException(status_code=401, detail="missing or invalid bearer token")
