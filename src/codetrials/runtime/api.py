# pyright: reportUnusedFunction=false, reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false, reportUnknownVariableType=false
"""Runtime decisions exposed as an HTTP service.

Stable reason codes, optional bearer-token auth, a simple in-memory rate limit,
and a FastAPI-generated OpenAPI spec at ``/openapi.json``. No source code is
stored; only normalized action metadata and decisions.
"""

from __future__ import annotations

import hmac
import os
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

from codetrials.db import RunRepository
from codetrials.runtime import create_runtime_session_record
from codetrials.runtime.policy import RuntimePolicyConfig
from codetrials.runtime.proxy import ProxyMode, RuntimeProxy

_RATE_LIMIT = 120  # requests per window
_WINDOW_SECONDS = 60


def create_runtime_api(
    repo_root: Path,
    *,
    token: str | None = None,
    mode: ProxyMode = "enforce",
    policy: RuntimePolicyConfig | None = None,
) -> FastAPI:
    root = repo_root.resolve()
    history = RunRepository(root)
    auth_token = token if token is not None else os.environ.get("CODETRIALS_RUNTIME_TOKEN")
    hits: dict[str, list[float]] = defaultdict(list)
    app = FastAPI(title="CodeTrials Runtime API", version="1.0.0")

    def _check_auth(authorization: str | None) -> None:
        if auth_token is None:
            return
        expected = f"Bearer {auth_token}"
        if not hmac.compare_digest((authorization or "").encode(), expected.encode()):
            raise HTTPException(status_code=401, detail="invalid or missing token")

    def _check_rate(request: Request) -> None:
        client = request.client.host if request.client else "local"
        now = time.monotonic()
        recent = [t for t in hits[client] if now - t < _WINDOW_SECONDS]
        if len(recent) >= _RATE_LIMIT:
            raise HTTPException(status_code=429, detail="rate limit exceeded")
        recent.append(now)
        hits[client] = recent

    @app.post("/api/runtime/sessions")
    async def create_session(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        payload = cast("dict[str, Any]", await request.json())
        agent = str(payload.get("agent", "")).strip()
        intent = str(payload.get("intent", "")).strip()
        if not agent or not intent:
            raise HTTPException(status_code=422, detail="agent and intent are required")
        record = create_runtime_session_record(
            agent_name=agent,
            raw_intent=intent,
            repo_id=str(payload.get("repo_id") or root),
        )
        history.insert_runtime_session(record)
        return JSONResponse({"session_id": record.id, "status": record.status})

    @app.post("/api/runtime/actions/preflight")
    async def preflight(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        payload = cast("dict[str, Any]", await request.json())
        session_id = str(payload.get("session_id", ""))
        source = payload.get("source")
        if not session_id or not isinstance(source, dict):
            raise HTTPException(status_code=422, detail="session_id and source are required")
        if payload.get("mode", mode) != mode or "policy" in payload:
            raise HTTPException(status_code=422, detail="Policy and mode are set on the server")
        proxy = RuntimeProxy(root, mode=mode, policy=policy)
        if history.get_runtime_session(session_id) is None:
            raise HTTPException(status_code=404, detail="unknown session")
        decision = proxy.preflight(session_id, cast("dict[str, object]", source))
        return JSONResponse(
            {
                "decision": decision.decision,
                "reason_code": decision.reason_code,
                "allowed": decision.allowed,
                "enforced": decision.enforced,
            }
        )

    @app.post("/api/runtime/actions/result")
    async def result(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        payload = cast("dict[str, Any]", await request.json())
        if not payload.get("session_id"):
            raise HTTPException(status_code=422, detail="session_id is required")
        # Observed results are advisory; only acknowledge (no source stored).
        return JSONResponse({"recorded": True})

    @app.get("/api/runtime/sessions/{session_id}")
    def get_session(
        session_id: str, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        session = history.get_runtime_session(session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="unknown session")
        return JSONResponse(
            {
                "session_id": session.id,
                "agent_name": session.agent_name,
                "status": session.status,
                "raw_intent": session.raw_intent,
                "created_at": session.created_at,
            }
        )

    @app.get("/api/runtime/sessions/{session_id}/decisions")
    def get_decisions(
        session_id: str, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        if history.get_runtime_session(session_id) is None:
            raise HTTPException(status_code=404, detail="unknown session")
        out: list[dict[str, object]] = []
        for entry in history.list_runtime_actions(session_id):
            for decision in entry.decisions:
                out.append(
                    {
                        "action_type": entry.action.action_type,
                        "action_status": entry.action.status,
                        "decision": decision.decision,
                        "reason_code": decision.reason_code,
                    }
                )
        return JSONResponse({"decisions": out})

    @app.get("/api/runtime/sessions/{session_id}/evidence")
    def get_evidence(
        session_id: str, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        if history.get_runtime_session(session_id) is None:
            raise HTTPException(status_code=404, detail="unknown session")
        actions = history.list_runtime_actions(session_id)
        blocked = sum(1 for e in actions for d in e.decisions if d.decision == "block")
        return JSONResponse(
            {
                "session_id": session_id,
                "actions": len(actions),
                "decisions": sum(len(e.decisions) for e in actions),
                "blocked": blocked,
            }
        )

    return app
