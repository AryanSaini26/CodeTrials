# pyright: reportUnusedFunction=false
"""Local source-free MCP Trust Fabric API."""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse

from codetrials.change.common import hash_obj
from codetrials.mcp_trust import store
from codetrials.mcp_trust.feed import FeedTarget, build_feed
from codetrials.mcp_trust.privacy import assert_mcp_public_artifact
from codetrials.mcp_trust.proof import build_proof, explain_proof, validate_proof_mapping
from codetrials.mcp_trust.report import build_report_model

MCP_TRUST_API_VERSION = "3.5"
_FEED_TARGETS: frozenset[str] = frozenset({"gateway", "change", "trust", "live", "adr"})


def create_mcp_trust_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    """Create a standalone local MCP Trust API."""

    app = FastAPI(title="CodeTrials MCP Trust Fabric API", version=MCP_TRUST_API_VERSION)
    register_mcp_trust_api(app, repo_root, token=token)
    return app


def register_mcp_trust_api(app: FastAPI, repo_root: Path, *, token: str | None = None) -> None:
    """Register source-free ``/api/mcp-trust/v1/*`` endpoints."""

    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_MCP_TRUST_API_TOKEN")

    def _check_auth(authorization: str | None) -> None:
        if auth_token is None:
            return
        if authorization != f"Bearer {auth_token}":
            raise HTTPException(status_code=401, detail="invalid or missing token")

    @app.get("/api/mcp-trust/v1/health")
    async def mcp_trust_api_health(
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        doctor = store.doctor(root)
        payload = _artifact_response(
            state=str(doctor["state"]),
            artifact="mcp_trust_health",
            payload=doctor,
            extra={"doctor": doctor, "status": store.status_summary(root)},
        )
        return _response(payload)

    @app.get("/api/mcp-trust/v1/report")
    async def mcp_trust_api_report(
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        report = build_report_model(root).to_public_dict()
        payload = _artifact_response(
            state="mcp_trust_report_ready",
            artifact="mcp_trust_report",
            payload=report,
            extra={
                "report": report,
                "policy_decision": _nested_string(report, "policy_summary", "policy_decision"),
                "proof_status": _nested_string(report, "proof_summary", "proof_status"),
            },
        )
        return _response(payload)

    @app.get("/api/mcp-trust/v1/latest/{artifact_name}")
    async def mcp_trust_api_latest(
        artifact_name: str,
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        if artifact_name not in store.LATEST_FILES:
            raise HTTPException(status_code=404, detail="MCP Trust artifact not found")
        artifact = store.load_latest(root, artifact_name)
        if artifact is None:
            raise HTTPException(status_code=404, detail="MCP Trust artifact not found")
        assert_mcp_public_artifact(artifact, source=artifact_name)
        payload = _artifact_response(
            state="mcp_trust_latest_artifact_ready",
            artifact="mcp_trust_latest_artifact",
            payload=artifact,
            extra={"artifact_name": artifact_name, "value": artifact},
        )
        return _response(payload)

    @app.post("/api/mcp-trust/v1/feeds/{target}")
    async def mcp_trust_api_feed(
        target: str,
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        if target not in _FEED_TARGETS:
            raise HTTPException(status_code=404, detail="MCP Trust feed target not found")
        feed = build_feed(root, cast("FeedTarget", target)).to_public_dict()
        store.save_latest(root, f"{target}-mcp-feed.json", feed)
        payload = _artifact_response(
            state="mcp_trust_feed_ready",
            artifact="mcp_trust_feed",
            payload=feed,
            extra={"target": target, "feed": feed},
        )
        return _response(payload)

    @app.get("/api/mcp-trust/v1/proof/verify")
    async def mcp_trust_api_proof_verify(
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        proof_payload = store.load_latest(root, "mcp-trust-proof.json")
        proof = (
            validate_proof_mapping(cast("Mapping[object, object]", proof_payload))
            if isinstance(proof_payload, Mapping)
            else build_proof(root)
        )
        explanation = explain_proof(proof, repo_root=root)
        payload = _artifact_response(
            state=(
                "mcp_trust_proof_verified"
                if explanation["signature_verified"] and explanation["latest_artifact_match"]
                else "mcp_trust_proof_unverified"
            ),
            artifact="mcp_trust_proof_verification",
            payload=explanation,
            extra={"verification": explanation},
        )
        return _response(payload)


def _artifact_response(
    *,
    state: str,
    artifact: str,
    payload: object,
    extra: dict[str, object] | None = None,
) -> dict[str, object]:
    body: dict[str, object] = {
        "schema_version": MCP_TRUST_API_VERSION,
        "state": state,
        "artifact": artifact,
        "artifact_hash": hash_obj(payload),
        "label": "pilot_candidate",
        "privacy": (
            "source-free MCP Trust API response; hashes, buckets, categories, "
            "summaries, proof status, artifact names, and reason codes only"
        ),
    }
    if extra:
        body.update(extra)
    assert_mcp_public_artifact(body, source="mcp-trust-api-response.json")
    return body


def _response(payload: Mapping[str, object]) -> JSONResponse:
    assert_mcp_public_artifact(dict(payload), source="mcp-trust-api-response.json")
    return JSONResponse(dict(payload))


def _nested_string(payload: Mapping[str, object], section: str, key: str) -> str:
    value = payload.get(section)
    if not isinstance(value, dict):
        return "unknown"
    section_payload = cast("dict[str, object]", value)
    result: Any = section_payload.get(key)
    if isinstance(result, str):
        return result
    return "unknown"
