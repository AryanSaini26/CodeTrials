# pyright: reportUnusedFunction=false, reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false, reportUnknownVariableType=false
"""Unified Console exposed as a local/self-hostable HTTP service (Phase 21).

State build/validate, setup/sessions/incidents/trust/evidence slices, linked-proof verification, and
recommended actions. Optional bearer-token auth. Responses carry only categories, buckets, hashes,
reason codes, and signatures — never source code, prompts, diffs, logs, or secrets. Local only.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse


def create_console_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    app = FastAPI(title="CodeTrials Unified Console API")
    register_console_api(app, repo_root, token=token)
    return app


def _load_state(root: Path) -> dict[str, Any]:
    from codetrials.console.state import build_state
    from codetrials.console.store import load_latest

    latest = load_latest(root, "console-state.json")
    if isinstance(latest, dict):
        return cast("dict[str, Any]", latest)
    config = load_latest(root, "console-config.yaml")
    return cast("dict[str, Any]", build_state(
        root / ".codetrials", config_text=config if isinstance(config, str) else None))


def register_console_api(app: FastAPI, repo_root: Path, *, token: str | None = None) -> None:
    """Register v1 Unified Console JSON API endpoints on an existing app."""
    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_CONSOLE_API_TOKEN")

    def _check_auth(authorization: str | None) -> None:
        if auth_token is None:
            return
        if authorization != f"Bearer {auth_token}":
            raise HTTPException(status_code=401, detail="invalid or missing token")

    def _slice(name: str) -> dict[str, Any]:
        value = _load_state(root).get(name)
        return cast("dict[str, Any]", value) if isinstance(value, dict) else {}

    def _list(name: str) -> list[Any]:
        value = _load_state(root).get(name)
        return cast("list[Any]", value) if isinstance(value, list) else []

    @app.post("/api/console/v1/state/build")
    async def console_api_build(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.console.state import build_state
        from codetrials.console.store import load_latest, save_latest

        config = load_latest(root, "console-config.yaml")
        state = build_state(root / ".codetrials",
                            config_text=config if isinstance(config, str) else None)
        save_latest(root, "console-state.json", state)
        return JSONResponse(cast("dict[str, Any]", state))

    @app.get("/api/console/v1/state")
    async def console_api_state() -> JSONResponse:
        return JSONResponse(_load_state(root))

    @app.post("/api/console/v1/state/validate")
    async def console_api_validate(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.console.schema import validate_state

        try:
            body = cast("dict[str, Any]", await request.json())
        except Exception:
            body = {}
        return JSONResponse(cast("dict[str, Any]", validate_state(body or _load_state(root))))

    @app.get("/api/console/v1/setup")
    async def console_api_setup() -> JSONResponse:
        return JSONResponse(_slice("setup"))

    @app.get("/api/console/v1/sessions")
    async def console_api_sessions() -> JSONResponse:
        return JSONResponse({"sessions": _list("sessions")})

    @app.get("/api/console/v1/sessions/{session_id}")
    async def console_api_session(session_id: str) -> JSONResponse:
        for session in _list("sessions"):
            if isinstance(session, dict) and str(
                cast("dict[str, Any]", session).get("session_hash")) == session_id:
                return JSONResponse(cast("dict[str, Any]", session))
        raise HTTPException(status_code=404, detail="session not found")

    @app.get("/api/console/v1/incidents")
    async def console_api_incidents() -> JSONResponse:
        return JSONResponse({"incidents": _list("incidents")})

    @app.get("/api/console/v1/incidents/{incident_id}")
    async def console_api_incident(incident_id: str) -> JSONResponse:
        for incident in _list("incidents"):
            if isinstance(incident, dict) and str(
                cast("dict[str, Any]", incident).get("incident_id")) == incident_id:
                return JSONResponse(cast("dict[str, Any]", incident))
        raise HTTPException(status_code=404, detail="incident not found")

    @app.get("/api/console/v1/trust")
    async def console_api_trust() -> JSONResponse:
        return JSONResponse(_slice("trust"))

    @app.get("/api/console/v1/evidence")
    async def console_api_evidence() -> JSONResponse:
        return JSONResponse(_slice("evidence"))

    @app.post("/api/console/v1/proofs/verify-linked")
    async def console_api_verify_linked(
        authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.console.evidence import verify_linked_proofs
        from codetrials.console.state import load_area_files

        area_files, _ = load_area_files(root / ".codetrials")
        return JSONResponse(cast("dict[str, Any]", verify_linked_proofs(area_files)))

    @app.get("/api/console/v1/recommended-actions")
    async def console_api_actions() -> JSONResponse:
        return JSONResponse({"recommended_next_actions": _list("recommended_next_actions")})
