# pyright: reportUnusedFunction=false
"""Local source-free Agentic Exposure Management API (Phase 16).

Exposes ``/api/exposure/v1/*`` endpoints that build and read source-free exposure artifacts. Every
response passes the forbidden-key guard before serialization. No endpoint scans real
clouds/networks, applies remediation, or changes real systems. Responses carry hashes, buckets,
categories, reason codes, and signatures only.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse

from codetrials.exposure import store
from codetrials.exposure.chokepoints import find_chokepoints
from codetrials.exposure.common import find_forbidden_keys, hash_obj
from codetrials.exposure.graph import build_from_repo
from codetrials.exposure.paths import enumerate_paths
from codetrials.exposure.policy_sim import parse_policy, run_policy_simulation
from codetrials.exposure.proof import explain_proof, verify_proof
from codetrials.exposure.reasons import BLAST_RADIUS_SCENARIOS
from codetrials.exposure.remediation import build_plan
from codetrials.exposure.reports import build_report_from_store
from codetrials.exposure.scorecard import build_scorecard
from codetrials.exposure.simulate import simulate

EXPOSURE_API_VERSION = "1.0"


def create_exposure_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    """Create a standalone local Agentic Exposure Management API."""
    app = FastAPI(title="CodeTrials Agentic Exposure API", version=EXPOSURE_API_VERSION)
    register_exposure_api(app, repo_root, token=token)
    return app


def _load(root: Path, name: str) -> dict[str, object] | None:
    payload = store.load_latest(root, name)
    return cast("dict[str, object]", payload) if isinstance(payload, dict) else None


def register_exposure_api(app: FastAPI, repo_root: Path, *, token: str | None = None) -> None:
    """Register source-free ``/api/exposure/v1/*`` endpoints."""
    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_EXPOSURE_API_TOKEN")

    def _check_auth(authorization: str | None) -> None:
        if auth_token is None:
            return
        if authorization != f"Bearer {auth_token}":
            raise HTTPException(status_code=401, detail="invalid or missing token")

    @app.get("/api/exposure/v1/health")
    async def exposure_api_health(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        doctor = store.doctor(root)
        return _response(_body("exposure_health", doctor, {
            "doctor": doctor, "status": store.status_summary(root)}))

    @app.post("/api/exposure/v1/graph/build")
    async def exposure_api_graph(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        graph = build_from_repo(root)
        store.save_latest(root, "exposure-graph.json", graph)
        return _response(_body("exposure_graph", graph, {"graph": graph}))

    @app.post("/api/exposure/v1/paths/enumerate")
    async def exposure_api_paths(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        result = enumerate_paths(_load(root, "exposure-graph.json"))
        store.save_latest(root, "exposure-paths.json", result)
        return _response(_body("exposure_paths", result, {"paths": result}))

    @app.post("/api/exposure/v1/blast-radius/simulate")
    async def exposure_api_blast(
        scenario: str = "compromised-agent",
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        if scenario not in BLAST_RADIUS_SCENARIOS:
            raise HTTPException(status_code=404, detail="unknown blast-radius scenario")
        result = simulate(scenario, _load(root, "exposure-graph.json"))
        store.save_latest(root, "blast-radius-simulation.json", result)
        return _response(_body("exposure_blast_radius", result, {"blast_radius": result}))

    @app.post("/api/exposure/v1/chokepoints/find")
    async def exposure_api_choke(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        result = find_chokepoints(_load(root, "exposure-paths.json"))
        store.save_latest(root, "control-chokepoints.json", result)
        return _response(_body("exposure_chokepoints", result, {"chokepoints": result}))

    @app.post("/api/exposure/v1/policy-simulator/run")
    async def exposure_api_policy(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.exposure.policy_sim import default_template

        policy = parse_policy(default_template())
        result = run_policy_simulation(policy, _load(root, "exposure-graph.json"))
        store.save_latest(root, "counterfactual-policy-result.json", result)
        return _response(_body("exposure_policy_simulation", result, {"policy_result": result}))

    @app.post("/api/exposure/v1/scorecard/build")
    async def exposure_api_scorecard(
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        scorecard = build_scorecard(
            _load(root, "exposure-graph.json"),
            paths=_load(root, "exposure-paths.json"),
            blast_radius=_load(root, "blast-radius-simulation.json"))
        store.save_latest(root, "exposure-scorecard.json", scorecard)
        return _response(_body("exposure_scorecard", scorecard, {"scorecard": scorecard}))

    @app.post("/api/exposure/v1/remediation/plan")
    async def exposure_api_remediation(
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        plan = build_plan(
            _load(root, "control-chokepoints.json"),
            _load(root, "exposure-scorecard.json"),
            _load(root, "blast-radius-simulation.json"))
        store.save_latest(root, "exposure-remediation-plan.json", plan)
        return _response(_body("exposure_remediation", plan, {"remediation": plan}))

    @app.post("/api/exposure/v1/proof/verify")
    async def exposure_api_proof(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        proof = _load(root, "agentic-exposure-proof.json")
        verified = verify_proof(proof) if proof is not None else False
        explanation = explain_proof(proof if proof is not None else {})
        state = "exposure_proof_verified" if verified else "exposure_proof_unverified"
        return _response(_body(
            "exposure_proof_verification", explanation,
            {"verification": explanation, "verified": verified}, state=state))

    @app.get("/api/exposure/v1/report")
    async def exposure_api_report(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        report = build_report_from_store(root)
        return _response(_body("exposure_report", report, {
            "report": report,
            "overall_exposure_bucket": report.get("overall_exposure_bucket", "unknown")}))

    @app.get("/api/exposure/v1/readiness")
    async def exposure_api_readiness(
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        doctor = store.doctor(root)
        return _response(_body("exposure_readiness", doctor, {
            "readiness": doctor, "initialized": doctor.get("initialized", False)}))


def _body(
    artifact: str, payload: object, extra: dict[str, object], *, state: str | None = None,
) -> dict[str, object]:
    if state is None:
        state = (
            str(cast("dict[str, object]", payload).get("state", "exposure_low"))
            if isinstance(payload, dict) else "exposure_low")
    body: dict[str, object] = {
        "schema_version": EXPOSURE_API_VERSION,
        "state": state,
        "artifact": artifact,
        "artifact_hash": hash_obj(cast("object", payload)),
        "label": "local_demo",
        "privacy": (
            "source-free exposure API response; hashes, buckets, categories, reason codes, and "
            "signatures only. Never scans real clouds/networks or changes real systems."
        ),
    }
    body.update(extra)
    return body


def _response(payload: Mapping[str, object]) -> JSONResponse:
    if find_forbidden_keys(dict(payload)):
        raise HTTPException(status_code=500, detail="exposure API response failed privacy check")
    return JSONResponse(dict(payload))
