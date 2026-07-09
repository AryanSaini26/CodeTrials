# pyright: reportUnusedFunction=false, reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false, reportUnknownVariableType=false
"""Production Pilot Runtime local API."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

from codetrials.pilot.runtime_store import pilot_latest, public_safe


def create_pilot_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    app = FastAPI(title="CodeTrials Production Pilot Runtime API")
    register_pilot_api(app, repo_root, token=token)
    return app


def register_pilot_api(app: FastAPI, repo_root: Path, *, token: str | None = None) -> None:
    """Register v1 pilot JSON API endpoints on an existing app."""
    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_PILOT_API_TOKEN")

    def _check_auth(authorization: str | None) -> None:
        if auth_token is None:
            return
        if authorization != f"Bearer {auth_token}":
            raise HTTPException(status_code=401, detail="invalid or missing token")

    async def _json(request: Request) -> dict[str, Any]:
        try:
            payload = await request.json()
        except Exception:
            return {}
        if not isinstance(payload, dict):
            raise HTTPException(status_code=400, detail="request body must be a JSON object")
        data = cast(dict[str, Any], payload)
        if not public_safe(data):
            raise HTTPException(status_code=400, detail="request contains forbidden private fields")
        return data

    def _write_json(name: str, payload: dict[str, object]) -> dict[str, object]:
        if not public_safe(payload):
            raise HTTPException(status_code=400, detail="payload contains forbidden private fields")
        latest = pilot_latest(root)
        latest.mkdir(parents=True, exist_ok=True)
        out = latest / name
        out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return payload

    def _load_latest(name: str) -> dict[str, object]:
        path = pilot_latest(root) / name
        if not path.is_file():
            raise HTTPException(status_code=404, detail=f"{name} not found")
        try:
            payload: object = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        if not isinstance(payload, dict):
            raise HTTPException(status_code=400, detail=f"{name} must be a JSON object")
        data = cast(dict[str, object], payload)
        if not public_safe(data):
            raise HTTPException(status_code=400, detail=f"{name} contains forbidden fields")
        return data

    def _events_payload(source: str, body: dict[str, Any]) -> dict[str, object]:
        events_obj = body.get("events", [])
        if not isinstance(events_obj, list):
            raise HTTPException(status_code=400, detail="events must be a list")
        events: list[dict[str, object]] = []
        for event in cast(list[object], events_obj):
            if not isinstance(event, dict):
                raise HTTPException(status_code=400, detail="each event must be a JSON object")
            safe_event = cast(dict[str, object], event)
            if not public_safe(safe_event):
                raise HTTPException(status_code=400, detail="event contains forbidden fields")
            events.append(safe_event)
        return {
            "schema_version": "2.7",
            "source": source,
            "event_count": len(events),
            "events": events,
            "privacy": (
                "source-free API payload; raw prompts, logs, diffs, code, and secrets omitted"
            ),
        }

    @app.post("/api/pilot/v1/init")
    async def pilot_api_init(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.pilot.runtime_store import init_runtime_layout, status_summary

        init_runtime_layout(root)
        return JSONResponse(cast(dict[str, Any], status_summary(root)))

    @app.get("/api/pilot/v1/status")
    async def pilot_api_status() -> JSONResponse:
        from codetrials.pilot.runtime_store import status_summary

        return JSONResponse(cast(dict[str, Any], status_summary(root)))

    @app.get("/api/pilot/v1/doctor")
    async def pilot_api_doctor() -> JSONResponse:
        from codetrials.pilot.runtime_store import doctor

        return JSONResponse(cast(dict[str, Any], doctor(root)))

    @app.post("/api/pilot/v1/github/events")
    async def pilot_api_github_events(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        payload = _events_payload("github", await _json(request))
        return JSONResponse(cast(dict[str, Any], _write_json("github-normalized.json", payload)))

    @app.post("/api/pilot/v1/mcp/events")
    async def pilot_api_mcp_events(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        payload = _events_payload("mcp", await _json(request))
        return JSONResponse(cast(dict[str, Any], _write_json("mcp-normalized.json", payload)))

    @app.post("/api/pilot/v1/ci/events")
    async def pilot_api_ci_events(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        payload = _events_payload("ci", await _json(request))
        return JSONResponse(cast(dict[str, Any], _write_json("ci-normalized.json", payload)))

    @app.post("/api/pilot/v1/agents/events")
    async def pilot_api_agent_events(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        payload = _events_payload("agent", await _json(request))
        return JSONResponse(cast(dict[str, Any], _write_json("agent-normalized.json", payload)))

    @app.post("/api/pilot/v1/telemetry/normalize")
    async def pilot_api_normalize(
        authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.pilot.telemetry_normalizer import SOURCE_FILENAMES, normalize_sources

        latest = pilot_latest(root)
        sources = {
            source: latest / filename
            for source, filename in SOURCE_FILENAMES.items()
            if (latest / filename).is_file()
        }
        if not sources:
            raise HTTPException(status_code=400, detail="no pilot telemetry sources found")
        document = normalize_sources(sources, latest / "normalized-telemetry.json")
        return JSONResponse(cast(dict[str, Any], document))

    @app.post("/api/pilot/v1/privacy/check")
    async def pilot_api_privacy_check(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.pilot.privacy import build_policy, check_telemetry

        body = await _json(request)
        telemetry = cast(dict[str, object], body.get("telemetry") or _load_latest(
            "normalized-telemetry.json"
        ))
        result = check_telemetry(telemetry, build_policy(str(body.get("profile", "source-free"))))
        _write_json("privacy-check.json", result)
        return JSONResponse(cast(dict[str, Any], result))

    @app.post("/api/pilot/v1/refresh")
    async def pilot_api_refresh(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.pilot.refresh import refresh_once

        result = refresh_once(root, out=pilot_latest(root) / "refresh-result.json")
        return JSONResponse(cast(dict[str, Any], result))

    @app.get("/api/pilot/v1/health")
    async def pilot_api_health() -> JSONResponse:
        from codetrials.pilot.health import build_health

        return JSONResponse(cast(dict[str, Any], build_health(root).to_dict()))

    @app.get("/api/pilot/v1/proofs/{proof_id}")
    async def pilot_api_proof(proof_id: str) -> JSONResponse:
        return JSONResponse(cast(dict[str, Any], _load_latest("pilot-proof.json")))

    @app.post("/api/pilot/v1/proofs/{proof_id}/verify")
    async def pilot_api_proof_verify(
        proof_id: str, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.pilot.proof import verify_pilot_proof

        result = verify_pilot_proof(root, pilot_latest(root) / "pilot-proof.json")
        return JSONResponse(cast(dict[str, Any], result))

    @app.get("/api/pilot/v1/metrics")
    async def pilot_api_metrics() -> JSONResponse:
        from codetrials.pilot.metrics import build_metrics

        return JSONResponse(build_metrics(root).model_dump(mode="json"))
