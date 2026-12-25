# pyright: reportUnusedFunction=false
"""Local source-free Agent Identity & Authorization Fabric API (Phase 19).

Exposes read-only ``/api/identity/v1/*`` endpoints. Responses contain hashes, buckets, categories,
summaries, recommendation/decision states, proof status, artifact names, and reason codes only —
never raw identities, tool names, scopes text, source, prompts, logs, or secrets. No endpoint grants
or revokes real access.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse

from codetrials.identity import store
from codetrials.identity.common import find_forbidden_keys, hash_obj
from codetrials.identity.feeds import build_feed, feed_filename
from codetrials.identity.proof import explain_proof, verify_proof
from codetrials.identity.reasons import FEED_TARGETS
from codetrials.identity.reports import build_report_from_store

IDENTITY_API_VERSION = "1.0"


def create_identity_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    """Create a standalone local Agent Identity & Authorization API."""
    app = FastAPI(title="CodeTrials Agent Identity Fabric API", version=IDENTITY_API_VERSION)
    register_identity_api(app, repo_root, token=token)
    return app


def register_identity_api(app: FastAPI, repo_root: Path, *, token: str | None = None) -> None:
    """Register source-free ``/api/identity/v1/*`` endpoints."""
    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_IDENTITY_API_TOKEN")

    def _check_auth(authorization: str | None) -> None:
        if auth_token is None:
            return
        if authorization != f"Bearer {auth_token}":
            raise HTTPException(status_code=401, detail="invalid or missing token")

    @app.get("/api/identity/v1/health")
    async def identity_api_health(
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        doctor = store.doctor(root)
        return _response(_body(
            state=str(doctor["state"]),
            artifact="identity_health",
            payload=doctor,
            extra={"doctor": doctor, "status": store.status_summary(root)}))

    @app.get("/api/identity/v1/report")
    async def identity_api_report(
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        report = build_report_from_store(root)
        return _response(_body(
            state="identity_report_ready",
            artifact="identity_report",
            payload=report,
            extra={
                "report": report,
                "recommendation": report.get("recommendation", "insufficient_evidence"),
                "proof_status": report.get("proof_status", "identity_proof_invalid"),
            }))

    @app.get("/api/identity/v1/latest/{artifact_name}")
    async def identity_api_latest(
        artifact_name: str,
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        if artifact_name not in store.LATEST_FILES:
            raise HTTPException(status_code=404, detail="identity artifact not found")
        artifact: object = store.load_latest(root, artifact_name)
        if artifact is None:
            raise HTTPException(status_code=404, detail="identity artifact not found")
        if isinstance(artifact, dict) and find_forbidden_keys(cast("dict[str, object]", artifact)):
            raise HTTPException(status_code=422, detail="identity artifact failed privacy check")
        return _response(_body(
            state="identity_latest_artifact_ready",
            artifact="identity_latest_artifact",
            payload=cast("object", artifact),
            extra={"artifact_name": artifact_name, "value": artifact}))

    @app.post("/api/identity/v1/feeds/{target}")
    async def identity_api_feed(
        target: str,
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        if target not in FEED_TARGETS:
            raise HTTPException(status_code=404, detail="identity feed target not found")

        def _dict(name: str) -> dict[str, object] | None:
            payload = store.load_latest(root, name)
            return cast("dict[str, object]", payload) if isinstance(payload, dict) else None

        feed = build_feed(
            target,
            policy=_dict("identity-policy-decision.json"),
            scope=_dict("scope-risk.json"),
            temporal=_dict("temporal-validity.json"),
            proof=_dict("identity-authorization-proof.json"),
            envelope=_dict("authorization-envelope.json"))
        store.save_latest(root, feed_filename(str(feed["feed_target"])), feed)
        return _response(_body(
            state="identity_feed_ready",
            artifact="identity_feed",
            payload=feed,
            extra={"target": target, "feed": feed}))

    @app.get("/api/identity/v1/proof/verify")
    async def identity_api_proof_verify(
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        proof_payload = store.load_latest(root, "identity-authorization-proof.json")
        proof = cast("dict[str, object]", proof_payload) if isinstance(proof_payload, dict) else {}
        verified = verify_proof(proof)
        explanation = explain_proof(proof)
        return _response(_body(
            state="identity_proof_verified" if verified else "identity_proof_unverified",
            artifact="identity_proof_verification",
            payload=explanation,
            extra={"verification": explanation, "verified": verified}))


def _body(
    *, state: str, artifact: str, payload: object, extra: dict[str, object] | None = None,
) -> dict[str, object]:
    body: dict[str, object] = {
        "schema_version": IDENTITY_API_VERSION,
        "state": state,
        "artifact": artifact,
        "artifact_hash": hash_obj(payload),
        "label": "local_demo",
        "privacy": (
            "source-free identity API response; hashes, buckets, categories, summaries, "
            "recommendation and decision states, proof status, artifact names, and reason codes "
            "only. Never grants or revokes real access."
        ),
    }
    if extra:
        body.update(extra)
    return body


def _response(payload: Mapping[str, object]) -> JSONResponse:
    forbidden = find_forbidden_keys(dict(payload))
    if forbidden:
        raise HTTPException(status_code=500, detail="identity API response failed privacy check")
    return JSONResponse(dict(payload))
