# pyright: reportUnusedFunction=false, reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false, reportUnknownVariableType=false
"""Agent Telemetry Sensor Runtime exposed as a local/self-hostable HTTP service (Phase 23).

Schema, privacy, per-source ingestion, normalize, store, export, replay, feeds, proofs, and metrics.
Optional bearer-token auth. Responses carry only categories, buckets, decisions, reason codes,
hashes, and signatures — never source code, prompts, diffs, logs, or secrets. Local/fixture only;
no network.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse


def create_sensor_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    app = FastAPI(title="CodeTrials Agent Telemetry Sensor Runtime API")
    register_sensor_api(app, repo_root, token=token)
    return app


def register_sensor_api(app: FastAPI, repo_root: Path, *, token: str | None = None) -> None:
    """Register v1 Sensor Runtime JSON API endpoints on an existing app."""
    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_SENSOR_API_TOKEN")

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

    def _events_from_body(body: dict[str, Any]) -> list[dict[str, object]]:
        raw = body.get("events")
        if isinstance(raw, list):
            return [cast("dict[str, object]", e)
                    for e in cast("list[Any]", raw) if isinstance(e, dict)]
        return []

    @app.post("/api/sensor/v1/init")
    async def sensor_api_init(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.sensor.store import init_layout

        init_layout(root)
        return JSONResponse({"state": "sensor_ready"})

    @app.get("/api/sensor/v1/status")
    async def sensor_api_status() -> JSONResponse:
        from codetrials.sensor.store import status_summary

        return JSONResponse(cast("dict[str, Any]", status_summary(root)))

    @app.get("/api/sensor/v1/schema")
    async def sensor_api_schema() -> JSONResponse:
        from codetrials.sensor.schema import export_schema

        return JSONResponse(cast("dict[str, Any]", export_schema()))

    @app.post("/api/sensor/v1/github/events")
    async def sensor_api_github(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.sensor.github import ingest_fixture

        return JSONResponse(cast("dict[str, Any]", ingest_fixture(await _json(request))))

    @app.post("/api/sensor/v1/mcp/events")
    async def sensor_api_mcp(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.sensor.mcp import ingest_fixture

        return JSONResponse(cast("dict[str, Any]", ingest_fixture(await _json(request))))

    @app.post("/api/sensor/v1/ci/events")
    async def sensor_api_ci(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.sensor.ci import ingest_fixture

        return JSONResponse(cast("dict[str, Any]", ingest_fixture(await _json(request))))

    @app.post("/api/sensor/v1/local-agent/events")
    async def sensor_api_local(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.sensor.local_agent import capture

        body = await _json(request)
        result = capture(
            agent=str(body.get("agent", "custom")), command=str(body.get("command", "")),
            mode="fixture")
        return JSONResponse(cast("dict[str, Any]", result))

    @app.post("/api/sensor/v1/normalize")
    async def sensor_api_normalize(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.sensor.normalize import normalize

        body = await _json(request)
        sources = cast("dict[str, Any]", body.get("sources", body))
        return JSONResponse(cast("dict[str, Any]", normalize(sources)))

    @app.post("/api/sensor/v1/privacy/check")
    async def sensor_api_privacy(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.sensor.privacy import check_privacy

        body = await _json(request)
        events = cast("list[object]", _events_from_body(body))
        return JSONResponse(cast("dict[str, Any]", check_privacy(events)))

    @app.post("/api/sensor/v1/store")
    async def sensor_api_store(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.sensor.event_store import build_store, verify_store

        body = await _json(request)
        store = build_store(_events_from_body(body))
        return JSONResponse(cast("dict[str, Any]", verify_store(store)))

    @app.post("/api/sensor/v1/export")
    async def sensor_api_export(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.sensor.export import SensorExportError, export_events

        body = await _json(request)
        fmt = str(body.get("format", "jsonl"))
        try:
            _, meta = export_events(_events_from_body(body), fmt)
        except SensorExportError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return JSONResponse(cast("dict[str, Any]", meta))

    @app.post("/api/sensor/v1/replay")
    async def sensor_api_replay(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.sensor.replay import replay

        body = await _json(request)
        target = body.get("target")
        result = replay(_events_from_body(body), target=str(target) if target else None)
        return JSONResponse(cast("dict[str, Any]", result))

    @app.post("/api/sensor/v1/feed/{target}")
    async def sensor_api_feed(
        target: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.sensor.feeds import build_feed

        body = await _json(request)
        return JSONResponse(cast("dict[str, Any]", build_feed(_events_from_body(body), target)))

    @app.get("/api/sensor/v1/proofs/{proof_id}")
    async def sensor_api_proof(proof_id: str) -> JSONResponse:
        from codetrials.sensor.store import load_latest

        raw = load_latest(root, "sensor-proof.json")
        return JSONResponse(cast("dict[str, Any]", raw) if isinstance(raw, dict) else {})

    @app.post("/api/sensor/v1/proofs/{proof_id}/verify")
    async def sensor_api_proof_verify(
        proof_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.sensor.proof import proof_from_dict, verify_proof

        proof = proof_from_dict(await _json(request))
        return JSONResponse({"valid": verify_proof(proof), "proof_id": proof.proof_id})

    @app.get("/api/sensor/v1/metrics")
    async def sensor_api_metrics() -> JSONResponse:
        from codetrials.sensor.metrics import build_metrics
        from codetrials.sensor.store import load_latest

        artifacts: dict[str, Any] = {}
        for name in ("github-events.json", "mcp-events.json", "ci-events.json",
                     "local-agent-events.json", "privacy-check.json", "sensor-proof.json"):
            value = load_latest(root, name)
            if value is not None:
                artifacts[name] = value
        return JSONResponse(cast("dict[str, Any]", build_metrics(artifacts)))
