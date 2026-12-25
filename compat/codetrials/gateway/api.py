# pyright: reportUnusedFunction=false, reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false, reportUnknownVariableType=false
"""Agent Access Gateway exposed as a local/self-hostable HTTP service (Phase 27).

Register agents/tools, attest, infer permissions, evaluate policy/calls, create context, plan/issue/
revoke fixture credentials, analyze data-flow, create approvals, quarantine/kill, and fetch/verify
gateway proofs and metrics. Optional bearer-token auth and an in-memory rate limit. Responses carry
only categories, buckets, labels, decisions, reason codes, hashes, and signatures. All operations
are local/fixture-based; no real network calls and no real credentials.
"""

from __future__ import annotations

import os
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse


def register_gateway_api(app: FastAPI, repo_root: Path, *, token: str | None = None) -> None:
    """Register v1 Gateway JSON API endpoints on an existing app."""
    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_GATEWAY_API_TOKEN")
    hits: dict[str, list[float]] = defaultdict(list)

    def _check_auth(authorization: str | None) -> None:
        if auth_token is None:
            return
        if authorization != f"Bearer {auth_token}":
            raise HTTPException(status_code=401, detail="invalid or missing token")

    def _check_rate(request: Request) -> None:
        client = request.client.host if request.client else "local"
        now = time.monotonic()
        recent = [t for t in hits[client] if now - t < 60]
        if len(recent) >= 120:
            raise HTTPException(status_code=429, detail="rate limit exceeded")
        recent.append(now)
        hits[client] = recent

    async def _json(request: Request) -> dict[str, Any]:
        try:
            return cast("dict[str, Any]", await request.json())
        except Exception:
            return {}

    @app.get("/api/gateway/v1/health")
    async def gateway_health() -> JSONResponse:
        return JSONResponse({"status": "ok"})

    @app.post("/api/gateway/v1/agents")
    async def gateway_register_agent(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.gateway.agents import register_agent, verify_agent

        payload = await _json(request)
        agent = verify_agent(register_agent(str(payload.get("name", "unknown"))))
        return JSONResponse({"agent": agent.to_dict()})

    @app.get("/api/gateway/v1/agents")
    async def gateway_list_agents(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.gateway.store import list_records

        return JSONResponse({"agents": list_records(root, "agents")})

    @app.post("/api/gateway/v1/tools")
    async def gateway_register_tool(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.gateway.tools import register_tool

        return JSONResponse({"tool": register_tool(await _json(request)).to_dict()})

    @app.get("/api/gateway/v1/tools")
    async def gateway_list_tools(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.gateway.store import list_records

        return JSONResponse({"tools": list_records(root, "tools")})

    @app.post("/api/gateway/v1/attest")
    async def gateway_attest(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.gateway.attestation import attest_tool, verify_attestation
        from codetrials.gateway.tools import register_tool

        tool = register_tool(await _json(request))
        attestation = attest_tool(tool)
        return JSONResponse({"attestation": attestation.to_dict(),
                             "verification": verify_attestation(attestation)})

    @app.post("/api/gateway/v1/permissions/infer")
    async def gateway_permissions_infer(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.gateway.permissions import infer_permissions
        from codetrials.gateway.tools import register_tool

        return JSONResponse({"permissions": infer_permissions(
            register_tool(await _json(request))).to_dict()})

    @app.post("/api/gateway/v1/policy/evaluate")
    async def gateway_policy_evaluate(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.gateway.call import normalize_call
        from codetrials.gateway.policy import default_policy, evaluate_call

        payload = await _json(request)
        decision = evaluate_call(normalize_call(payload), policy=default_policy())
        return JSONResponse({"decision": decision.to_dict()})

    @app.post("/api/gateway/v1/context")
    async def gateway_context(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.gateway.context import manual_context

        payload = await _json(request)
        context = manual_context(
            task_category=str(payload.get("task_category", "unknown")),
            risk_domain=str(payload.get("risk_domain", "unknown")))
        return JSONResponse({"context": context.to_dict()})

    @app.post("/api/gateway/v1/credentials/plan")
    async def gateway_credentials_plan(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.gateway.agents import register_agent, verify_agent
        from codetrials.gateway.context import manual_context
        from codetrials.gateway.credentials import plan_credentials
        from codetrials.gateway.tools import register_tool

        payload = await _json(request)
        agent = verify_agent(register_agent(str(payload.get("agent", "claude-code"))))
        tool = register_tool(cast("dict[str, Any]", payload.get("tool", {})))
        plan = plan_credentials(agent, tool, manual_context())
        return JSONResponse({"credential_plan": plan.to_dict()})

    @app.post("/api/gateway/v1/credentials/issue")
    async def gateway_credentials_issue(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.gateway.credentials import (
            CredentialError,
            credential_plan_from_dict,
            issue_credentials,
        )

        payload = await _json(request)
        try:
            lease = issue_credentials(credential_plan_from_dict(
                cast("dict[str, Any]", payload.get("plan", {}))))
        except CredentialError as error:
            raise HTTPException(status_code=409, detail=str(error)) from error
        return JSONResponse({"credential_lease": lease.to_dict()})

    @app.post("/api/gateway/v1/credentials/revoke")
    async def gateway_credentials_revoke(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.gateway.credentials import credential_lease_from_dict, revoke_lease

        payload = await _json(request)
        lease = revoke_lease(credential_lease_from_dict(
            cast("dict[str, Any]", payload.get("lease", {}))), confirm=True)
        return JSONResponse({"credential_lease": lease.to_dict()})

    @app.post("/api/gateway/v1/calls/evaluate")
    async def gateway_call_evaluate(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.gateway.call import normalize_call
        from codetrials.gateway.policy import default_policy, evaluate_call

        decision = evaluate_call(normalize_call(await _json(request)), policy=default_policy())
        return JSONResponse({"decision": decision.to_dict()})

    @app.post("/api/gateway/v1/dataflow/analyze")
    async def gateway_dataflow_analyze(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.gateway.dataflow import analyze_dataflow

        return JSONResponse({"dataflow": analyze_dataflow(await _json(request)).to_dict()})

    @app.post("/api/gateway/v1/approvals")
    async def gateway_approvals(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.gateway.approvals import create_approval
        from codetrials.gateway.call import call_decision_from_dict

        payload = await _json(request)
        approval = create_approval(call_decision_from_dict(
            cast("dict[str, Any]", payload.get("decision", {}))))
        return JSONResponse({"approval": approval.to_dict()})

    @app.post("/api/gateway/v1/quarantine")
    async def gateway_quarantine(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.gateway.enforcement import quarantine_tool

        payload = await _json(request)
        event = quarantine_tool(str(payload.get("tool_id", "tool")),
                                reason=str(payload.get("reason", "suspicious-tool")), confirm=True)
        return JSONResponse({"quarantine": event.to_dict()})

    @app.post("/api/gateway/v1/kill")
    async def gateway_kill(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.gateway.enforcement import kill_session

        payload = await _json(request)
        event = kill_session(str(payload.get("session_id", "session")),
                             reason=str(payload.get("reason", "policy-violation")), confirm=True)
        return JSONResponse({"kill_event": event.to_dict()})

    @app.get("/api/gateway/v1/proofs/{proof_id}")
    async def gateway_get_proof(
        proof_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.gateway.store import load_latest

        proof = load_latest(root, "gateway-proof.json")
        if not isinstance(proof, dict):
            raise HTTPException(status_code=404, detail="no proof")
        return JSONResponse(cast("dict[str, Any]", proof))

    @app.post("/api/gateway/v1/proofs/{proof_id}/verify")
    async def gateway_verify_proof(
        proof_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.gateway.proof import gateway_proof_from_dict, verify_gateway_proof
        from codetrials.gateway.store import load_latest

        payload = await _json(request)
        if not payload:
            stored = load_latest(root, "gateway-proof.json")
            payload = cast("dict[str, Any]", stored) if isinstance(stored, dict) else {}
        verified = verify_gateway_proof(gateway_proof_from_dict(payload))
        return JSONResponse({"verified": verified})

    @app.get("/api/gateway/v1/metrics")
    async def gateway_metrics(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.gateway.metrics import compute_metrics

        return JSONResponse(compute_metrics(root))


def create_gateway_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    """Create a standalone Gateway API app."""
    app = FastAPI(title="CodeTrials Agent Access Gateway API", version="1.0.0")
    register_gateway_api(app, repo_root, token=token)
    return app
