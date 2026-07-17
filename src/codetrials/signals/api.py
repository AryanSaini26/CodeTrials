# pyright: reportUnusedFunction=false
"""Local source-free Signal Exchange API (v4.4, Trial 052).

Exposes ``/api/signals/v1/*`` endpoints for the continuous-assurance story: read the transmitter
metadata and event registry, generate/verify events, run the receiver ingest+apply flow, and read
reports/readiness. Every response passes the source-free guard (which rejects raw tokens, endpoint
URLs, and secrets). No endpoint makes a live external call, issues a real credential, or changes a
customer system.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from fastapi import Body, FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse

from codetrials.exchange.common import find_forbidden_keys, hash_obj
from codetrials.exchange.privacy import find_raw_exchange_keys

SIGNALS_API_VERSION = "1.0"


def create_signals_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    app = FastAPI(title="CodeTrials Signal Exchange API", version=SIGNALS_API_VERSION)
    register_signals_api(app, repo_root, token=token)
    return app


def register_signals_api(app: FastAPI, repo_root: Path, *, token: str | None = None) -> None:
    """Register source-free ``/api/signals/v1/*`` endpoints."""
    _ = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_SIGNALS_API_TOKEN")

    def _check_auth(authorization: str | None) -> None:
        if auth_token is None:
            return
        if authorization != f"Bearer {auth_token}":
            raise HTTPException(status_code=401, detail="invalid or missing token")

    @app.get("/api/signals/v1/health")
    async def api_health(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        return _response({"schema_version": SIGNALS_API_VERSION, "status": "ok",
                          "transmitter_reports_facts_only": True, "label": "local_demo"})

    @app.get("/api/signals/v1/transmitter")
    async def api_transmitter(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.signals.transmitter.metadata import TransmitterMetadata, build_metadata

        metadata = build_metadata(TransmitterMetadata(
            issuer="vendor-a", supported_event_types=(
                "passport-revoked", "evidence-freshness-change", "assurance-objective-change")))
        return _response(_body("transmitter", metadata, {"transmitter": metadata}))

    @app.get("/api/signals/v1/events")
    async def api_events(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.signals.events.registry import EVENT_TYPES

        events = [e.to_public_dict() for e in EVENT_TYPES]
        return _response(_body("events", events, {"event_types": events}))

    @app.post("/api/signals/v1/events/verify")
    async def api_verify(
        body: object = Body(default=None), authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.exchange.signing import verifier_from_public_hex
        from codetrials.signals.set import token as set_token

        if not isinstance(body, dict):
            raise HTTPException(status_code=400, detail="expected a JSON object")
        data = cast("dict[str, object]", body)
        if find_raw_exchange_keys(data):
            raise HTTPException(status_code=422, detail="body contains raw/private keys")
        try:
            verifier = verifier_from_public_hex(str(data.get("public_key_hex", "")))
        except ValueError:
            raise HTTPException(status_code=400, detail="invalid public key") from None
        result = set_token.verify_set(
            data.get("token"), verifier, audience=str(data.get("audience", "")),
            issuer=str(data.get("issuer", "")),
            now_epoch=int(cast("int", data.get("now_epoch", 0))))
        return _response(_body("verification", {"ok": result.ok}, {
            "verified": result.ok, "reason_codes": list(result.reason_codes)}))

    @app.post("/api/signals/v1/receiver/apply")
    async def api_apply(
        body: object = Body(default=None), authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.signals import demo

        _ = body
        summary = demo.run_demo("evidence-degrades-after-admission")
        return _response(_body("receiver_decision", summary, {
            "local_decision": summary["local_decision"],
            "permit_revoked": summary["permit_revoked"]}))

    @app.get("/api/signals/v1/reports")
    async def api_reports(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.signals import demo
        from codetrials.signals.proof import continuous_assurance_report

        report = continuous_assurance_report(demo.run_demo())
        return _response(_body("reports", report, {"continuous_assurance": report}))

    @app.get("/api/signals/v1/readiness")
    async def api_readiness(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.signals import conformance

        conf = conformance.run_conformance()
        adv = conformance.run_adversarial()
        return _response(_body("readiness", {"c": conf["all_passed"]}, {
            "conformance_all_passed": conf["all_passed"], "adversarial_all_blocked": adv[
                "all_blocked"]}))


def _body(artifact: str, payload: object, extra: dict[str, object]) -> dict[str, object]:
    body: dict[str, object] = {
        "schema_version": SIGNALS_API_VERSION,
        "artifact": artifact,
        "artifact_hash": hash_obj(payload),
        "label": "local_demo",
        "privacy": (
            "source-free Signal Exchange API response; hashes, buckets, categories, reason codes, "
            "and signatures only. No live call, credential issuance, or system change."
        ),
    }
    body.update(extra)
    return body


def _response(payload: Mapping[str, object]) -> JSONResponse:
    if find_forbidden_keys(dict(payload)) or find_raw_exchange_keys(dict(payload)):
        raise HTTPException(status_code=500, detail="Signal API response failed privacy check")
    return JSONResponse(dict(payload))
