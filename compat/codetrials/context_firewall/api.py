# pyright: reportUnusedFunction=false, reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false, reportUnknownVariableType=false
"""Context Firewall exposed as a local/self-hosted HTTP service.

Submit context units, evaluate actions, fetch the provenance graph and influence
report, list tools, and fetch/verify context proofs. Optional bearer-token auth, a
simple in-memory rate limit, and a FastAPI-generated OpenAPI spec at ``/openapi.json``.
Responses carry only categories, hashes, decisions, and reason codes — no raw context.
"""

from __future__ import annotations

import os
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Literal, cast

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

_RATE_LIMIT = 120
_WINDOW_SECONDS = 60


def create_context_firewall_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_CONTEXT_TOKEN")
    hits: dict[str, list[float]] = defaultdict(list)
    app = FastAPI(title="CodeTrials Context Firewall API", version="1.0.0")

    def _check_auth(authorization: str | None) -> None:
        if auth_token is None:
            return
        if authorization != f"Bearer {auth_token}":
            raise HTTPException(status_code=401, detail="invalid or missing token")

    def _check_rate(request: Request) -> None:
        client = request.client.host if request.client else "local"
        now = time.monotonic()
        recent = [t for t in hits[client] if now - t < _WINDOW_SECONDS]
        if len(recent) >= _RATE_LIMIT:
            raise HTTPException(status_code=429, detail="rate limit exceeded")
        recent.append(now)
        hits[client] = recent

    @app.get("/api/context-firewall/v1/health")
    async def health() -> JSONResponse:
        return JSONResponse({"status": "ok"})

    @app.post("/api/context-firewall/v1/context")
    async def submit_context(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.context_firewall.intake import make_context_unit
        from codetrials.context_firewall.model import CONTEXT_CLASSES
        from codetrials.context_firewall.store import load_units, save_units

        payload = cast("dict[str, Any]", await request.json())
        session_id = str(payload.get("session_id", "adhoc-session"))
        context_class = str(payload.get("context_class", "comment"))
        if context_class not in CONTEXT_CLASSES:
            raise HTTPException(status_code=400, detail="invalid context_class")
        unit = make_context_unit(
            session_id=session_id, content=str(payload.get("content", "")),
            context_class=context_class,
        )
        save_units(root, session_id, [*load_units(root, session_id), unit])
        return JSONResponse(unit.to_public_dict())

    @app.post("/api/context-firewall/v1/evaluate-action")
    async def evaluate_action(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.context_firewall.gate import GateMode, evaluate_session, session_decision

        payload = cast("dict[str, Any]", await request.json())
        session_id = str(payload.get("session_id", ""))
        mode = str(payload.get("mode", "enforce"))
        if mode not in ("observe", "warn", "enforce"):
            raise HTTPException(status_code=400, detail="invalid mode")
        gate_mode: GateMode = mode
        decisions = evaluate_session(root, session_id, mode=gate_mode)
        return JSONResponse({
            "session_id": session_id, "decision": session_decision(decisions),
            "decisions": [d.to_dict() for d in decisions],
        })

    @app.get("/api/context-firewall/v1/graph/{session_id}")
    async def get_graph(session_id: str) -> JSONResponse:
        from codetrials.context_firewall.graph import build_graph

        return JSONResponse(build_graph(root, session_id).to_dict())

    @app.get("/api/context-firewall/v1/influence/{action_id}")
    async def get_influence(action_id: str) -> JSONResponse:
        from codetrials.context_firewall.graph import build_graph
        from codetrials.context_firewall.influence import analyze_influence
        from codetrials.context_firewall.store import latest_session_id

        session_id = latest_session_id(root)
        if session_id is None:
            raise HTTPException(status_code=404, detail="no session")
        action = analyze_influence(build_graph(root, session_id)).for_action(action_id)
        if action is None:
            raise HTTPException(status_code=404, detail="no such action")
        return JSONResponse(action.to_dict())

    @app.get("/api/context-firewall/v1/tools")
    async def get_tools() -> JSONResponse:
        from codetrials.context_firewall.tools import load_tools

        return JSONResponse([t.to_dict() for t in load_tools(root)])

    @app.get("/api/context-firewall/v1/proofs/{session_id}")
    async def get_proof(session_id: str) -> JSONResponse:
        from codetrials.context_firewall.proof import build_context_proof

        return JSONResponse(build_context_proof(root, session_id).to_dict())

    @app.post("/api/context-firewall/v1/proofs/{session_id}/verify")
    async def verify_proof(session_id: str) -> JSONResponse:
        from codetrials.context_firewall.proof import build_context_proof, verify_context_proof

        proof = build_context_proof(root, session_id)
        verified: Literal[True, False] = verify_context_proof(proof)
        return JSONResponse({"proof_id": proof.proof_id, "verified": verified,
                             "decision": proof.decision})

    return app
