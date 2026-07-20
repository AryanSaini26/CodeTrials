"""FastAPI surface for local source-free v4.7 underwriting summaries."""
# pyright: reportUnusedFunction=false

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Header, HTTPException

from codetrials.underwriting.commercial import (
    build_underwriting_commercial_offers,
    recommended_underwriting_pilot,
    underwriting_frontend_routes,
)
from codetrials.underwriting.conformance import run_underwriting_conformance
from codetrials.underwriting.privacy import assert_underwriting_public_artifact
from codetrials.underwriting.readiness import (
    overall_status,
    underwriting_readiness,
    underwriting_readiness_summary,
)

UNDERWRITING_API_VERSION = "4.7"

UNDERWRITING_API_AREAS: tuple[str, ...] = (
    "submissions",
    "exposure",
    "incidents",
    "evidence",
    "appetite",
    "recommendations",
    "conditions",
    "records",
    "portfolio",
    "scenarios",
    "covenants",
    "renewals",
    "claims-evidence",
    "contributions",
    "benchmarks",
    "partner-workspaces",
    "readiness",
)


def create_underwriting_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    """Create a standalone local v4.7 underwriting API."""

    app = FastAPI(
        title="CodeTrials Agent Risk Intelligence + Underwriting API",
        version=UNDERWRITING_API_VERSION,
    )
    register_underwriting_api(app, repo_root, token=token)
    return app


def register_underwriting_api(
    app: FastAPI,
    repo_root: Path,
    *,
    token: str | None = None,
) -> None:
    """Register source-free ``/api/underwriting/v1/*`` routes."""

    root = repo_root

    @app.get("/api/underwriting/v1")
    async def underwriting_api_index(
        authorization: str | None = Header(default=None),
    ) -> dict[str, object]:
        _require_token(token, authorization)
        payload: dict[str, object] = {
            "api_version": UNDERWRITING_API_VERSION,
            "areas": list(UNDERWRITING_API_AREAS),
            "privacy": "source-free local underwriting API; private workspace contents omitted",
        }
        assert_underwriting_public_artifact(payload, source="underwriting-api-index.json")
        return payload

    @app.get("/api/underwriting/v1/readiness")
    async def underwriting_api_readiness(
        authorization: str | None = Header(default=None),
    ) -> dict[str, object]:
        _require_token(token, authorization)
        checks = underwriting_readiness(root)
        payload: dict[str, object] = {
            "status": overall_status(root, checks),
            "summary": underwriting_readiness_summary(checks),
            "checks": [check.to_public_dict() for check in checks],
            "privacy": "source-free readiness response; private evidence omitted",
        }
        assert_underwriting_public_artifact(payload, source="underwriting-api-readiness.json")
        return payload

    @app.get("/api/underwriting/v1/conformance")
    async def underwriting_api_conformance(
        target: str = "all",
        authorization: str | None = Header(default=None),
    ) -> dict[str, object]:
        _require_token(token, authorization)
        return run_underwriting_conformance(target).to_public_dict()

    @app.get("/api/underwriting/v1/commercial-offers")
    async def underwriting_api_commercial_offers(
        authorization: str | None = Header(default=None),
    ) -> dict[str, object]:
        _require_token(token, authorization)
        payload: dict[str, object] = {
            "offers": [offer.to_public_dict() for offer in build_underwriting_commercial_offers()],
            "recommended_pilot": recommended_underwriting_pilot(),
            "privacy": "source-free commercial package; no customer or revenue claims",
        }
        assert_underwriting_public_artifact(payload, source="underwriting-api-offers.json")
        return payload

    @app.get("/api/underwriting/v1/frontend-routes")
    async def underwriting_api_frontend_routes(
        authorization: str | None = Header(default=None),
    ) -> dict[str, object]:
        _require_token(token, authorization)
        payload: dict[str, object] = {
            "routes": [route.to_public_dict() for route in underwriting_frontend_routes()],
            "privacy": "source-free frontend route manifest",
        }
        assert_underwriting_public_artifact(payload, source="underwriting-api-routes.json")
        return payload

    @app.get("/api/underwriting/v1/{area}")
    async def underwriting_api_area(
        area: str,
        authorization: str | None = Header(default=None),
    ) -> dict[str, object]:
        _require_token(token, authorization)
        if area not in UNDERWRITING_API_AREAS:
            raise HTTPException(status_code=404, detail="unknown underwriting area")
        payload = _area_payload(area)
        assert_underwriting_public_artifact(payload, source=f"underwriting-api-{area}.json")
        return payload


def _area_payload(area: str) -> dict[str, object]:
    return {
        "area": area,
        "status": "available",
        "artifact_policy": "source_free_projection_only",
        "private_workspace_policy": "private_material_omitted_from_api_response",
        "human_decision_boundary": "insurance_decisions_remain_external_human_actions",
        "reason_codes": ["UNDERWRITING_TECHNICAL_FACTS_ONLY"],
        "privacy": f"source-free underwriting {area} API response",
    }


def _require_token(token: str | None, authorization: str | None) -> None:
    if token is None:
        return
    expected = f"Bearer {token}"
    if authorization != expected:
        raise HTTPException(status_code=401, detail="missing or invalid bearer token")


__all__ = [
    "UNDERWRITING_API_AREAS",
    "UNDERWRITING_API_VERSION",
    "create_underwriting_api",
    "register_underwriting_api",
]
