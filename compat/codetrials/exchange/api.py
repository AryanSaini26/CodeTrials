# pyright: reportUnusedFunction=false
"""Local source-free Agent Trust Exchange API (Trial 057).

Exposes ``/api/exchange/v1/*`` endpoints for the admission story: read decision vocabularies, run
the bundled north-star demo, run the adversarial attack suite, and independently verify a Decision
Receipt, action permit, trust bundle, or cross-org assurance proof. Every response passes the
forbidden-key and source-free guards before serialization. No endpoint makes a live external call,
issues a real credential, changes a customer system, or runs a background daemon. Responses carry
hashes, buckets, categories, reason codes, and signatures only.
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

EXCHANGE_API_VERSION = "1.0"


def create_exchange_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    app = FastAPI(title="CodeTrials Agent Trust Exchange API", version=EXCHANGE_API_VERSION)
    register_exchange_api(app, repo_root, token=token)
    return app


def register_exchange_api(app: FastAPI, repo_root: Path, *, token: str | None = None) -> None:
    """Register source-free ``/api/exchange/v1/*`` endpoints."""
    _ = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_EXCHANGE_API_TOKEN")

    def _check_auth(authorization: str | None) -> None:
        if auth_token is None:
            return
        if authorization != f"Bearer {auth_token}":
            raise HTTPException(status_code=401, detail="invalid or missing token")

    @app.get("/api/exchange/v1/reasons")
    async def api_reasons(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.exchange.reasons import ADMISSION_DECISIONS, EXCHANGE_REASON_CODES

        codes = [code.to_dict() for code in EXCHANGE_REASON_CODES]
        return _response(_body("reasons", codes, {
            "admission_decisions": list(ADMISSION_DECISIONS), "reason_codes": codes}))

    @app.get("/api/exchange/v1/demo")
    async def api_demo(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.exchange.demo import build_demo_fixture

        fixture = build_demo_fixture()
        return _response(_body("demo", fixture, {"demo": fixture}))

    @app.get("/api/exchange/v1/attack-suite")
    async def api_attack_suite(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.exchange.demo import attack_suite_report

        report = attack_suite_report()
        return _response(_body("attack_suite", report, {"attack_suite": report}))

    @app.post("/api/exchange/v1/verify")
    async def api_verify(
        body: object = Body(default=None),
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.exchange.admission import verify_receipt
        from codetrials.exchange.federation import (
            is_exchange_proof,
            verify_assurance_proof,
            verify_trust_bundle,
        )
        from codetrials.exchange.permits import verify_permit

        if not isinstance(body, dict):
            raise HTTPException(status_code=400, detail="expected a JSON artifact")
        data: dict[str, object] = cast("dict[str, object]", body)
        if find_raw_exchange_keys(data):
            raise HTTPException(status_code=422, detail="artifact contains raw/private keys")
        # A north-star demo fixture is verified through its embedded Decision Receipt.
        decision = data.get("admission_decision")
        if isinstance(decision, dict):
            receipt = cast("dict[str, object]", decision).get("receipt")
            if isinstance(receipt, dict):
                data = cast("dict[str, object]", receipt)
        artifact_type, ok = "unknown", False
        if "request_hash" in data and "decision" in data:
            artifact_type, ok = "decision_receipt", verify_receipt(data)
        elif "permit_id" in data:
            artifact_type = "action_permit"
            ok = verify_permit(
                data, capability=str(data.get("capability_category", "")),
                surface=str(data.get("protected_surface", "")),
                audience_hash=str(data.get("audience_hash", "")),
                now="0000-01-01T00:00:00Z").permit_status in ("valid", "expired", "spent")
        elif is_exchange_proof(data):
            if "trust_bundle_hash" in data:
                artifact_type, ok = "trust_bundle", verify_trust_bundle(data)
            else:
                artifact_type = "assurance_proof"
                ok = verify_assurance_proof(
                    data, trust_bundle=None,
                    relying_audience=str(data.get("relying_audience", ""))).proof_status != (
                        "tampered")
        return _response(_body("verification", data, {
            "artifact_type": artifact_type, "signature_ok": ok,
            "reason_code": "EXCHANGE_PASSPORT_VALID" if ok else "EXCHANGE_PASSPORT_TAMPERED"}))


def _body(artifact: str, payload: object, extra: dict[str, object]) -> dict[str, object]:
    body: dict[str, object] = {
        "schema_version": EXCHANGE_API_VERSION,
        "artifact": artifact,
        "artifact_hash": hash_obj(payload),
        "label": "local_demo",
        "privacy": (
            "source-free Agent Trust Exchange API response; hashes, buckets, categories, reason "
            "codes, and signatures only. No live call, credential issuance, or system change."
        ),
    }
    body.update(extra)
    return body


def _response(payload: Mapping[str, object]) -> JSONResponse:
    if find_forbidden_keys(dict(payload)) or find_raw_exchange_keys(dict(payload)):
        raise HTTPException(status_code=500, detail="Exchange API response failed privacy check")
    return JSONResponse(dict(payload))


EXCHANGE_API_V2_VERSION = "2.0"


def register_exchange_v2_api(app: FastAPI, repo_root: Path, *, token: str | None = None) -> None:
    """Register source-free ``/api/exchange/v2/*`` endpoints (public-key trust; offline)."""
    _ = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_EXCHANGE_API_TOKEN")

    def _check_auth(authorization: str | None) -> None:
        if auth_token is None:
            return
        if authorization != f"Bearer {auth_token}":
            raise HTTPException(status_code=401, detail="invalid or missing token")

    def _body_dict(body: object) -> dict[str, object]:
        if not isinstance(body, dict):
            raise HTTPException(status_code=400, detail="expected a JSON object")
        data = cast("dict[str, object]", body)
        if find_raw_exchange_keys(data):
            raise HTTPException(status_code=422, detail="artifact contains raw/private keys")
        return data

    @app.get("/api/exchange/v2/health")
    async def api_v2_health(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        return _response({"schema_version": EXCHANGE_API_V2_VERSION, "status": "ok",
                          "public_key_trust": True, "label": "local_demo"})

    @app.get("/api/exchange/v2/issuer")
    async def api_v2_issuer(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.exchange.bilateral import build_vendor

        metadata = build_vendor().public_metadata()
        return _response(_body("issuer", metadata, {"issuer": metadata}))

    @app.post("/api/exchange/v2/passports/verify")
    async def api_v2_passport_verify(
        body: object = Body(default=None), authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.exchange import passport_v2
        from codetrials.exchange.signing import verifier_from_public_hex

        data = _body_dict(body)
        env = data.get("envelope")
        public_key = str(data.get("public_key_hex", ""))
        try:
            verifier = verifier_from_public_hex(public_key)
        except ValueError:
            raise HTTPException(status_code=400, detail="invalid public key") from None
        result = passport_v2.verify_passport(env, verifier)
        return _response(_body("passport_verification", result.to_public_dict(),
                               result.to_public_dict()))

    @app.post("/api/exchange/v2/receipts/verify")
    async def api_v2_receipt_verify(
        body: object = Body(default=None), authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.exchange import receipts_v2
        from codetrials.exchange.signing import verifier_from_public_hex

        data = _body_dict(body)
        try:
            verifier = verifier_from_public_hex(str(data.get("public_key_hex", "")))
        except ValueError:
            raise HTTPException(status_code=400, detail="invalid public key") from None
        result = receipts_v2.verify_receipt(data.get("envelope"), verifier)
        return _response(_body("receipt_verification", {"ok": result.ok},
                               {"ok": result.ok, "decision": result.decision,
                                "reason_codes": list(result.reason_codes)}))

    @app.post("/api/exchange/v2/admission/evaluate")
    async def api_v2_admission(
        body: object = Body(default=None), authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.exchange.bilateral import run_bilateral_demo

        _ = _body_dict(body) if body is not None else {}
        demo = run_bilateral_demo()
        return _response(_body("admission", demo, {
            "mcp_decision": demo["mcp_decision"], "github_decision": demo["github_decision"],
            "admitted": demo["admitted"]}))

    @app.get("/api/exchange/v2/pilot/status")
    async def api_v2_pilot_status(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.exchange.pilot_appliance import run_once

        report = run_once()
        return _response(_body("pilot_status", report, {
            "admitted": report["admitted"],
            "no_shared_signing_secret": report["no_shared_signing_secret"]}))

    @app.get("/api/exchange/v2/metrics")
    async def api_v2_metrics(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.exchange.pilot_appliance import pilot_metrics_scaffold

        scaffold = pilot_metrics_scaffold()
        return _response(_body("metrics", scaffold, {"metrics": scaffold}))
