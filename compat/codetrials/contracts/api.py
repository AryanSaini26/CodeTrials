# pyright: reportUnusedFunction=false
"""Local source-free Assurance Contracts API (Trial 050).

Exposes ``/api/contracts/v1/*`` endpoints that create/compile/run contracts, read results/trend/
exceptions/remediation/proof/renewal, and verify proofs. Every response passes the forbidden-key
guard before serialization. No endpoint makes a live external call, changes a customer system, or
runs a background daemon. Responses carry hashes, buckets, categories, reason codes, and signatures
only.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from fastapi import Body, FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse

from codetrials.contracts import store
from codetrials.contracts.common import find_forbidden_keys, hash_obj

CONTRACTS_API_VERSION = "1.0"


def create_contracts_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    app = FastAPI(title="CodeTrials Assurance Contracts API", version=CONTRACTS_API_VERSION)
    register_contracts_api(app, repo_root, token=token)
    return app


def register_contracts_api(app: FastAPI, repo_root: Path, *, token: str | None = None) -> None:
    """Register source-free ``/api/contracts/v1/*`` endpoints."""
    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_CONTRACTS_API_TOKEN")

    def _check_auth(authorization: str | None) -> None:
        if auth_token is None:
            return
        if authorization != f"Bearer {auth_token}":
            raise HTTPException(status_code=401, detail="invalid or missing token")

    def _contract() -> object:
        from codetrials.contracts.schema import load_contract

        raw = store.load_latest(root, "contract.yaml")
        return load_contract(raw) if isinstance(raw, str) else {}

    @app.post("/api/contracts/v1/contracts")
    async def api_create(
        body: object = Body(default=None),
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.contracts.profiles import build_contract, render_contract_yaml

        profile = str(cast("dict[str, object]", body).get("profile", "continuous-assurance")) if (
            isinstance(body, dict)) else "continuous-assurance"
        contract = build_contract(profile)
        store.save_latest(root, "contract.yaml", render_contract_yaml(contract))
        return _response(_body("contract", contract, {"contract": contract}))

    @app.get("/api/contracts/v1/contracts/{contract_id}")
    async def api_get(
        contract_id: str, authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.contracts.compiler import explain_contract

        contract = _contract()
        return _response(_body("contract", contract, {
            "contract_id": contract_id, "explanation": explain_contract(contract)}))

    @app.post("/api/contracts/v1/contracts/{contract_id}/compile")
    async def api_compile(
        contract_id: str, authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.contracts.compiler import compile_contract

        plan = compile_contract(_contract())
        store.save_latest(root, "compiled-plan.json", plan)
        return _response(_body("compiled_plan", plan, {"plan": plan}))

    @app.post("/api/contracts/v1/contracts/{contract_id}/run")
    async def api_run(
        contract_id: str, authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.contracts.run import run_and_record

        run = run_and_record(root, _contract())
        return _response(_body("assurance_run", run, {"run": run}))

    @app.get("/api/contracts/v1/contracts/{contract_id}/results")
    async def api_results(
        contract_id: str, authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        results = store.latest_dict(root, "assurance-results.json") or {}
        return _response(_body("assurance_results", results, {"results": results}))

    @app.get("/api/contracts/v1/contracts/{contract_id}/trend")
    async def api_trend(
        contract_id: str, authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.contracts.trend import build_trend

        ledger: object = store.load_latest(root, "result-ledger.json") or {}
        trend = build_trend(ledger)
        return _response(_body("trend", trend, {"trend": trend}))

    @app.get("/api/contracts/v1/contracts/{contract_id}/exceptions")
    async def api_exceptions(
        contract_id: str, authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        exceptions = store.latest_dict(root, "exceptions.json") or {"exceptions": []}
        return _response(_body("exceptions", exceptions, {"exceptions": exceptions}))

    @app.get("/api/contracts/v1/contracts/{contract_id}/remediation")
    async def api_remediation(
        contract_id: str, authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.contracts.accountability import build_remediation_plan

        plan = build_remediation_plan(store.latest_dict(root, "assurance-run.json") or {})
        return _response(_body("remediation", plan, {"remediation": plan}))

    @app.get("/api/contracts/v1/contracts/{contract_id}/proof")
    async def api_proof(
        contract_id: str, authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.contracts.proof import build_manifest, build_proof

        manifest = build_manifest(run=store.latest_dict(root, "assurance-run.json") or {})
        proof = build_proof(manifest)
        store.save_latest(root, "contract-proof.json", proof)
        return _response(_body("contract_proof", proof, {"proof": proof}))

    @app.post("/api/contracts/v1/proofs/verify")
    async def api_verify(
        body: object = Body(default=None),
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.contracts.proof import explain_proof, verify_proof

        proof: object = cast("dict[str, object]", body) if isinstance(body, dict) else (
            store.latest_dict(root, "contract-proof.json") or {})
        verified = verify_proof(proof)
        return _response(_body(
            "contract_proof_verification", explain_proof(proof),
            {"verification": explain_proof(proof), "verified": verified}))

    @app.get("/api/contracts/v1/contracts/{contract_id}/renewal")
    async def api_renewal(
        contract_id: str, authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.contracts.renewal import evaluate_renewal

        renewal = evaluate_renewal(
            run=store.latest_dict(root, "assurance-run.json") or {},
            proof=store.latest_dict(root, "contract-proof.json"))
        return _response(_body("renewal", renewal, {"renewal": renewal}))

    @app.get("/api/contracts/v1/readiness")
    async def api_readiness(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        doctor = store.doctor(root)
        return _response(_body("readiness", doctor, {
            "readiness": doctor, "initialized": doctor.get("initialized", False)}))


def _body(
    artifact: str, payload: object, extra: dict[str, object],
) -> dict[str, object]:
    body: dict[str, object] = {
        "schema_version": CONTRACTS_API_VERSION,
        "artifact": artifact,
        "artifact_hash": hash_obj(payload),
        "label": "local_demo",
        "privacy": (
            "source-free Assurance Contracts API response; hashes, buckets, categories, reason "
            "codes, and signatures only. No live call or customer-system change."
        ),
    }
    body.update(extra)
    return body


def _response(payload: Mapping[str, object]) -> JSONResponse:
    if find_forbidden_keys(dict(payload)):
        raise HTTPException(status_code=500, detail="Contracts API response failed privacy check")
    return JSONResponse(dict(payload))
