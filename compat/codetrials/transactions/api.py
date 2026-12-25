"""Local, source-free FastAPI surface for v4.9 transactions."""
# pyright: reportUnusedFunction=false

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Header, HTTPException

from codetrials.transactions.chaos import run_all_scenarios
from codetrials.transactions.commercial import recommended_transaction_pilot
from codetrials.transactions.conformance import run_conformance_suites
from codetrials.transactions.pilot import transaction_pilot_appliance
from codetrials.transactions.readiness import (
    overall_status,
    readiness_summary,
    transaction_readiness,
)
from codetrials.transactions.verifier import verify_transaction_payload

TRANSACTION_API_VERSION = "4.9"
TRANSACTION_API_AREAS: tuple[str, ...] = (
    "intents",
    "plans",
    "participants",
    "preconditions",
    "reservations",
    "approvals",
    "transactions",
    "steps",
    "compensation",
    "reconciliation",
    "receipts",
    "chaos",
    "conformance",
    "readiness",
)


def create_transaction_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    app = FastAPI(title="CodeTrials Transaction API", version=TRANSACTION_API_VERSION)
    register_transaction_api(app, repo_root, token=token)
    return app


def register_transaction_api(
    app: FastAPI, repo_root: Path, *, token: str | None = None
) -> None:
    @app.get("/api/transactions/v1")
    async def index(
        authorization: str | None = Header(default=None),
    ) -> dict[str, object]:
        _require_token(token, authorization)
        return {
            "api_version": TRANSACTION_API_VERSION,
            "areas": list(TRANSACTION_API_AREAS),
            "external_mutations": "disabled_by_default",
            "boundary": "source-free local transaction API",
        }

    @app.get("/api/transactions/v1/readiness")
    async def readiness(
        authorization: str | None = Header(default=None),
    ) -> dict[str, object]:
        _require_token(token, authorization)
        checks = transaction_readiness(repo_root)
        return {
            "status": overall_status(repo_root, checks),
            "summary": readiness_summary(checks),
            "checks": [check.to_public_dict() for check in checks],
        }

    @app.get("/api/transactions/v1/commercial-offer")
    async def offer(
        authorization: str | None = Header(default=None),
    ) -> dict[str, object]:
        _require_token(token, authorization)
        return recommended_transaction_pilot().model_dump(mode="json")

    @app.get("/api/transactions/v1/pilot-appliance")
    async def appliance(
        authorization: str | None = Header(default=None),
    ) -> dict[str, object]:
        _require_token(token, authorization)
        return transaction_pilot_appliance()

    @app.get("/api/transactions/v1/{area}")
    async def area(
        area: str,
        authorization: str | None = Header(default=None),
    ) -> dict[str, object]:
        _require_token(token, authorization)
        _require_area(area)
        if area == "chaos":
            return run_all_scenarios()
        if area == "conformance":
            return run_conformance_suites()
        return _projection(area)

    @app.post("/api/transactions/v1/{area}")
    async def operation(
        area: str,
        payload: dict[str, object],
        authorization: str | None = Header(default=None),
    ) -> dict[str, object]:
        _require_token(token, authorization)
        _require_area(area)
        if area == "receipts":
            result = verify_transaction_payload(payload)
            if result is None:
                raise HTTPException(status_code=422, detail="unrecognized transaction artifact")
            return {
                "area": area,
                "result": {
                    "ok": result.ok,
                    "artifact_type": result.artifact_type,
                    "summary": result.summary,
                    "details": list(result.details),
                },
            }
        return _projection(area)


def _projection(area: str) -> dict[str, object]:
    return {
        "area": area,
        "status": "available",
        "mode": "offline_first",
        "external_mutations": "disabled_by_default",
    }


def _require_area(area: str) -> None:
    if area not in TRANSACTION_API_AREAS:
        raise HTTPException(status_code=404, detail="unknown transaction area")


def _require_token(token: str | None, authorization: str | None) -> None:
    if token is not None and authorization != f"Bearer {token}":
        raise HTTPException(status_code=401, detail="missing or invalid bearer token")

