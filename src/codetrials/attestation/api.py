"""Local, source-free FastAPI surface for v4.8 runtime attestation."""
# pyright: reportUnusedFunction=false

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Header, HTTPException

from codetrials.attestation.commercial import (
    attestation_frontend_routes,
    recommended_attested_runtime_pilot,
)
from codetrials.attestation.providers import (
    AwsNitroProvider,
    AzureAttestationProvider,
    ConfidentialContainersProvider,
    DeterministicFixtureProvider,
    GcpAttestationProvider,
    NvidiaGpuProvider,
    SoftwareEmulatedProvider,
    SpiffeWorkloadProvider,
    TpmQuoteProvider,
    provider_compatibility,
)
from codetrials.attestation.readiness import (
    attestation_readiness,
    overall_status,
    readiness_summary,
)
from codetrials.attestation.verifier import (
    attestation_verifier_dict,
    verify_attestation_payload,
)

ATTESTATION_API_VERSION = "4.8"
ATTESTATION_API_AREAS: tuple[str, ...] = (
    "manifests",
    "provenance",
    "references",
    "endorsements",
    "evidence",
    "verification",
    "results",
    "workload-identity",
    "secret-release",
    "receipts",
    "monitoring",
    "provider-status",
    "readiness",
)


def create_attestation_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    app = FastAPI(title="CodeTrials Runtime Attestation API", version=ATTESTATION_API_VERSION)
    register_attestation_api(app, repo_root, token=token)
    return app


def register_attestation_api(
    app: FastAPI,
    repo_root: Path,
    *,
    token: str | None = None,
) -> None:
    @app.get("/api/attestation/v1")
    async def attestation_api_index(
        authorization: str | None = Header(default=None),
    ) -> dict[str, object]:
        _require_token(token, authorization)
        return {
            "api_version": ATTESTATION_API_VERSION,
            "areas": list(ATTESTATION_API_AREAS),
            "frontend_routes": attestation_frontend_routes(),
            "boundary": "source-free local API; evidence values and private identifiers omitted",
        }

    @app.get("/api/attestation/v1/readiness")
    async def attestation_api_readiness(
        authorization: str | None = Header(default=None),
    ) -> dict[str, object]:
        _require_token(token, authorization)
        checks = attestation_readiness(repo_root)
        return {
            "status": overall_status(repo_root, checks),
            "summary": readiness_summary(checks),
            "checks": [check.to_public_dict() for check in checks],
        }

    @app.get("/api/attestation/v1/provider-status")
    async def attestation_api_provider_status(
        authorization: str | None = Header(default=None),
    ) -> dict[str, object]:
        _require_token(token, authorization)
        return {"providers": _providers(), "live_collection": "disabled_by_default"}

    @app.get("/api/attestation/v1/commercial-offer")
    async def attestation_api_commercial_offer(
        authorization: str | None = Header(default=None),
    ) -> dict[str, object]:
        _require_token(token, authorization)
        return recommended_attested_runtime_pilot().model_dump(mode="json")

    @app.get("/api/attestation/v1/{area}")
    async def attestation_api_area(
        area: str,
        authorization: str | None = Header(default=None),
    ) -> dict[str, object]:
        _require_token(token, authorization)
        _require_area(area)
        return _area_projection(area)

    @app.post("/api/attestation/v1/{area}")
    async def attestation_api_operation(
        area: str,
        payload: dict[str, object],
        authorization: str | None = Header(default=None),
    ) -> dict[str, object]:
        _require_token(token, authorization)
        _require_area(area)
        if area in {"verification", "results", "receipts", "workload-identity"}:
            result = verify_attestation_payload(payload)
            if result is None:
                raise HTTPException(status_code=422, detail="unrecognized attestation artifact")
            return {
                "area": area,
                "result": attestation_verifier_dict(result),
                "boundary": "offline source-free verification",
            }
        return _area_projection(area)


def _providers() -> list[dict[str, object]]:
    return provider_compatibility(
        [
            AwsNitroProvider(),
            AzureAttestationProvider(),
            ConfidentialContainersProvider(),
            DeterministicFixtureProvider(),
            GcpAttestationProvider(),
            NvidiaGpuProvider(),
            SoftwareEmulatedProvider(),
            SpiffeWorkloadProvider(),
            TpmQuoteProvider(),
        ]
    )


def _area_projection(area: str) -> dict[str, object]:
    return {
        "area": area,
        "status": "available",
        "mode": "offline_first",
        "hardware_claim_policy": "fixture_and_software_evidence_never_claim_hardware_backing",
        "boundary": "source-free projection; raw evidence and secret values are not returned",
    }


def _require_area(area: str) -> None:
    if area not in ATTESTATION_API_AREAS:
        raise HTTPException(status_code=404, detail="unknown attestation area")


def _require_token(token: str | None, authorization: str | None) -> None:
    if token is not None and authorization != f"Bearer {token}":
        raise HTTPException(status_code=401, detail="missing or invalid bearer token")


__all__ = [
    "ATTESTATION_API_AREAS",
    "ATTESTATION_API_VERSION",
    "create_attestation_api",
    "register_attestation_api",
]
