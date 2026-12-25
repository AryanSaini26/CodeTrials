# pyright: reportUnusedFunction=false
"""Local source-free Control Tower API (Phase 19).

Exposes ``/api/control-tower/v1/*`` endpoints that build and read source-free continuous-monitoring
artifacts. Every response passes the forbidden-key guard before serialization. No endpoint runs a
daemon, exports alerts/tickets, opens tickets, or remediates. Responses carry hashes, buckets,
categories, reason codes, and signatures only.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse

from codetrials.control_tower import store
from codetrials.control_tower.common import find_forbidden_keys, hash_obj
from codetrials.control_tower.controls import validate_controls
from codetrials.control_tower.drift import compare
from codetrials.control_tower.exports import build_alert_preview, build_ticket_preview
from codetrials.control_tower.proof import explain_proof, verify_proof
from codetrials.control_tower.reports import build_report_from_store
from codetrials.control_tower.slo import evaluate_slos
from codetrials.control_tower.snapshot import build_from_repo
from codetrials.control_tower.triage import prioritize

CONTROL_TOWER_API_VERSION = "1.0"


def create_control_tower_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    """Create a standalone local Control Tower API."""
    app = FastAPI(title="CodeTrials Control Tower API", version=CONTROL_TOWER_API_VERSION)
    register_control_tower_api(app, repo_root, token=token)
    return app


def _load(root: Path, name: str) -> dict[str, object] | None:
    payload = store.load_latest(root, name)
    return cast("dict[str, object]", payload) if isinstance(payload, dict) else None


def register_control_tower_api(
    app: FastAPI, repo_root: Path, *, token: str | None = None,
) -> None:
    """Register source-free ``/api/control-tower/v1/*`` endpoints."""
    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get(
        "CODETRIALS_CONTROL_TOWER_API_TOKEN")

    def _check_auth(authorization: str | None) -> None:
        if auth_token is None:
            return
        if authorization != f"Bearer {auth_token}":
            raise HTTPException(status_code=401, detail="invalid or missing token")

    @app.get("/api/control-tower/v1/health")
    async def ct_api_health(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        doctor = store.doctor(root)
        return _response(_body("control_tower_health", doctor, {
            "doctor": doctor, "status": store.status_summary(root)}))

    @app.post("/api/control-tower/v1/snapshot/create")
    async def ct_api_snapshot(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        previous = store.load_latest(root, "posture-snapshot.json")
        snapshot = build_from_repo(root)
        if previous is not None:
            store.save_latest(root, "previous-snapshot.json", previous)
        store.save_latest(root, "posture-snapshot.json", snapshot)
        return _response(_body("control_tower_snapshot", snapshot, {"snapshot": snapshot}))

    @app.post("/api/control-tower/v1/drift/compare")
    async def ct_api_drift(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        result = compare(
            _load(root, "previous-snapshot.json"), _load(root, "posture-snapshot.json"))
        store.save_latest(root, "risk-drift.json", result)
        return _response(_body("control_tower_drift", result, {"drift": result}))

    @app.post("/api/control-tower/v1/controls/validate")
    async def ct_api_controls(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        result = validate_controls(_load(root, "posture-snapshot.json"))
        store.save_latest(root, "control-validation-status.json", result)
        return _response(_body("control_tower_controls", result, {"controls": result}))

    @app.post("/api/control-tower/v1/slo/evaluate")
    async def ct_api_slo(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        result = evaluate_slos(_load(root, "posture-snapshot.json"))
        store.save_latest(root, "policy-slo-status.json", result)
        return _response(_body("control_tower_slo", result, {"slo": result}))

    @app.post("/api/control-tower/v1/triage/prioritize")
    async def ct_api_triage(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        result = prioritize(
            _load(root, "risk-drift.json"), _load(root, "control-validation-status.json"),
            _load(root, "policy-slo-status.json"), _load(root, "posture-snapshot.json"))
        store.save_latest(root, "triage-plan.json", result)
        return _response(_body("control_tower_triage", result, {"triage": result}))

    @app.post("/api/control-tower/v1/remediation/mobilize")
    async def ct_api_mobilize(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.control_tower.mobilization import build_plan

        plan = build_plan(_load(root, "triage-plan.json"))
        store.save_latest(root, "mobilization-plan.json", plan)
        return _response(_body("control_tower_mobilization", plan, {"mobilization": plan}))

    @app.post("/api/control-tower/v1/alerts/preview")
    async def ct_api_alerts(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        preview = build_alert_preview(
            "security-team", snapshot=_load(root, "posture-snapshot.json"),
            drift=_load(root, "risk-drift.json"), slo=_load(root, "policy-slo-status.json"),
            triage=_load(root, "triage-plan.json"))
        store.save_latest(root, "alert-preview.json", preview)
        return _response(_body("control_tower_alert_preview", preview, {"alert": preview}))

    @app.post("/api/control-tower/v1/tickets/preview")
    async def ct_api_tickets(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        preview = build_ticket_preview(
            "engineering", snapshot=_load(root, "posture-snapshot.json"),
            triage=_load(root, "triage-plan.json"),
            mobilization=_load(root, "mobilization-plan.json"))
        store.save_latest(root, "ticket-preview.json", preview)
        return _response(_body("control_tower_ticket_preview", preview, {"ticket": preview}))

    @app.post("/api/control-tower/v1/proof/verify")
    async def ct_api_proof(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        proof = _load(root, "control-tower-proof.json")
        verified = verify_proof(proof) if proof is not None else False
        explanation = explain_proof(proof if proof is not None else {})
        state = "control_tower_proof_verified" if verified else "control_tower_proof_unverified"
        return _response(_body(
            "control_tower_proof_verification", explanation,
            {"verification": explanation, "verified": verified}, state=state))

    @app.get("/api/control-tower/v1/digest/weekly")
    async def ct_api_digest(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.control_tower.digests import build_digest_from_store

        digest = build_digest_from_store(root, period="weekly")
        return _response(_body("control_tower_digest", digest, {"digest": digest}))

    @app.get("/api/control-tower/v1/report")
    async def ct_api_report(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        report = build_report_from_store(root)
        return _response(_body("control_tower_report", report, {"report": report}))

    @app.get("/api/control-tower/v1/readiness")
    async def ct_api_readiness(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        doctor = store.doctor(root)
        return _response(_body("control_tower_readiness", doctor, {
            "readiness": doctor, "initialized": doctor.get("initialized", False)}))


def _body(
    artifact: str, payload: object, extra: dict[str, object], *, state: str | None = None,
) -> dict[str, object]:
    if state is None:
        state = (
            str(cast("dict[str, object]", payload).get("state", "control_tower_healthy"))
            if isinstance(payload, dict) else "control_tower_healthy")
    body: dict[str, object] = {
        "schema_version": CONTROL_TOWER_API_VERSION,
        "state": state,
        "artifact": artifact,
        "artifact_hash": hash_obj(cast("object", payload)),
        "label": "local_demo",
        "privacy": (
            "source-free Control Tower API response; hashes, buckets, categories, reason codes, "
            "and signatures only. No daemon, live export, ticket, or remediation."
        ),
    }
    body.update(extra)
    return body


def _response(payload: Mapping[str, object]) -> JSONResponse:
    if find_forbidden_keys(dict(payload)):
        raise HTTPException(
            status_code=500, detail="Control Tower API response failed privacy check")
    return JSONResponse(dict(payload))
