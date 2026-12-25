# pyright: reportUnusedFunction=false, reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false, reportUnknownVariableType=false
"""Agent Detection & Response exposed as a local/self-hostable HTTP service (Phase 35).

Ingest, sessions, detections, correlate, incidents, score, investigate, response-plan, respond,
proofs, and metrics. Optional bearer-token auth. Responses carry only categories, buckets,
decisions, reason codes, hashes, and signatures — never payloads or private data. Local/fixture;
no network.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse


def create_adr_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    app = FastAPI(title="CodeTrials Agent Detection & Response API")
    register_adr_api(app, repo_root, token=token)
    return app


def register_adr_api(app: FastAPI, repo_root: Path, *, token: str | None = None) -> None:
    """Register v1 ADR JSON API endpoints on an existing app."""
    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_ADR_API_TOKEN")

    def _check_auth(authorization: str | None) -> None:
        if auth_token is None:
            return
        if authorization != f"Bearer {auth_token}":
            raise HTTPException(status_code=401, detail="invalid or missing token")

    async def _json(request: Request) -> dict[str, Any]:
        try:
            return cast("dict[str, Any]", await request.json())
        except Exception:
            return {}

    def _latest(name: str) -> dict[str, Any]:
        from codetrials.adr.store import load_latest

        raw = load_latest(root, name)
        return cast("dict[str, Any]", raw) if isinstance(raw, dict) else {}

    def _sessions() -> list[dict[str, Any]]:
        return cast("list[dict[str, Any]]", _latest("agent-sessions.json").get("sessions", []))

    @app.post("/api/adr/v1/ingest")
    async def adr_api_ingest(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.adr.store import save_latest
        from codetrials.adr.telemetry import build_manifest

        manifest = build_manifest(root, root / ".codetrials")
        save_latest(root, "telemetry-manifest.json", manifest)
        return JSONResponse(cast("dict[str, Any]", manifest))

    @app.post("/api/adr/v1/sessions/build")
    async def adr_api_sessions_build(
        authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.adr.ingest import SOURCE_OUTPUT
        from codetrials.adr.sessions import build_sessions, sessions_bundle
        from codetrials.adr.store import save_latest

        telemetry: dict[str, Any] = {}
        for source, name in SOURCE_OUTPUT.items():
            projection = _latest(name)
            if projection:
                telemetry[source] = projection
        bundle = sessions_bundle(build_sessions(telemetry))
        save_latest(root, "agent-sessions.json", bundle)
        return JSONResponse(cast("dict[str, Any]", bundle))

    @app.get("/api/adr/v1/sessions")
    async def adr_api_sessions() -> JSONResponse:
        return JSONResponse({"sessions": _sessions()})

    @app.get("/api/adr/v1/sessions/{session_id}")
    async def adr_api_session(session_id: str) -> JSONResponse:
        from codetrials.adr.sessions import find_session

        session = find_session(_sessions(), session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="session not found")
        return JSONResponse(cast("dict[str, Any]", session))

    @app.get("/api/adr/v1/detections")
    async def adr_api_detections() -> JSONResponse:
        from codetrials.adr.detections import export_catalog

        return JSONResponse(cast("dict[str, Any]", export_catalog()))

    @app.post("/api/adr/v1/detect")
    async def adr_api_detect(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.adr.engine import run_detections
        from codetrials.adr.packs import build_pack, parse_pack
        from codetrials.adr.store import load_latest, save_latest

        body = await _json(request)
        pack_text = load_latest(root, "detection-pack.yaml")
        pack = parse_pack(pack_text) if isinstance(pack_text, str) else build_pack(
            str(body.get("profile", "github-mcp-ci")))
        artifact = run_detections(_sessions(), pack)
        save_latest(root, "detection-results.json", artifact)
        return JSONResponse(cast("dict[str, Any]", artifact))

    @app.post("/api/adr/v1/correlate")
    async def adr_api_correlate(
        authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.adr.correlate import correlate
        from codetrials.adr.store import save_latest

        graph = correlate(_latest("detection-results.json"), _sessions())
        save_latest(root, "correlation-graph.json", graph)
        return JSONResponse(cast("dict[str, Any]", graph))

    @app.get("/api/adr/v1/incidents")
    async def adr_api_incidents() -> JSONResponse:
        return JSONResponse(_latest("adr-incidents.json"))

    @app.get("/api/adr/v1/incidents/{incident_id}")
    async def adr_api_incident(incident_id: str) -> JSONResponse:
        from codetrials.adr.incidents import find_incident

        incidents = cast(
            "list[dict[str, Any]]", _latest("adr-incidents.json").get("incidents", []))
        incident = find_incident(incidents, incident_id)
        if incident is None:
            raise HTTPException(status_code=404, detail="incident not found")
        return JSONResponse(cast("dict[str, Any]", incident))

    @app.post("/api/adr/v1/score")
    async def adr_api_score(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.adr.score import score_run
        from codetrials.adr.store import save_latest

        score = score_run(_latest("detection-results.json"), _latest("adr-incidents.json"))
        save_latest(root, "risk-score.json", score)
        return JSONResponse(cast("dict[str, Any]", score))

    @app.post("/api/adr/v1/investigate")
    async def adr_api_investigate(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.adr.incidents import find_incident
        from codetrials.adr.investigate import build_timeline

        body = await _json(request)
        incidents = cast(
            "list[dict[str, Any]]", _latest("adr-incidents.json").get("incidents", []))
        incident = find_incident(incidents, str(body.get("incident_id", "incident_001")))
        if incident is None:
            raise HTTPException(status_code=404, detail="incident not found")
        return JSONResponse(cast(
            "dict[str, Any]", build_timeline(incident, _latest("detection-results.json"))))

    @app.post("/api/adr/v1/response-plan")
    async def adr_api_response_plan(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.adr.incidents import find_incident
        from codetrials.adr.response import build_response_plan

        body = await _json(request)
        incidents = cast(
            "list[dict[str, Any]]", _latest("adr-incidents.json").get("incidents", []))
        incident = find_incident(incidents, str(body.get("incident_id", "incident_001")))
        if incident is None:
            raise HTTPException(status_code=404, detail="incident not found")
        return JSONResponse(cast("dict[str, Any]", build_response_plan(incident)))

    @app.post("/api/adr/v1/respond")
    async def adr_api_respond(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.adr.incidents import find_incident
        from codetrials.adr.respond import execute_response
        from codetrials.adr.response import build_response_plan

        body = await _json(request)
        incidents = cast(
            "list[dict[str, Any]]", _latest("adr-incidents.json").get("incidents", []))
        incident = find_incident(incidents, str(body.get("incident_id", "incident_001")))
        if incident is None:
            raise HTTPException(status_code=404, detail="incident not found")
        plan = build_response_plan(incident)
        # API defaults to dry-run; confirm must be an explicit body flag.
        result = execute_response(plan, confirm=bool(body.get("confirm", False)))
        return JSONResponse(cast("dict[str, Any]", result))

    @app.get("/api/adr/v1/proofs/{proof_id}")
    async def adr_api_proof(proof_id: str) -> JSONResponse:
        return JSONResponse(_latest("adr-proof.json"))

    @app.post("/api/adr/v1/proofs/{proof_id}/verify")
    async def adr_api_proof_verify(
        proof_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.adr.proof import proof_from_dict, verify_proof

        body = await _json(request)
        proof = proof_from_dict(body)
        return JSONResponse({"valid": verify_proof(proof), "proof_id": proof.proof_id})

    @app.get("/api/adr/v1/metrics")
    async def adr_api_metrics() -> JSONResponse:
        from codetrials.adr.metrics import build_metrics

        return JSONResponse(cast("dict[str, Any]", build_metrics(root)))
