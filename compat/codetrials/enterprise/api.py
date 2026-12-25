# pyright: reportUnusedFunction=false, reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false, reportUnknownVariableType=false
"""Enterprise Agent Security Gateway exposed as a local/self-hostable HTTP service (v2.3).

Init/status/integrations, inventory build/fetch, policy evaluate, evaluate-events, audit-log fetch,
proof verify, and health. Optional bearer-token auth. Responses carry only categories, buckets,
labels, decisions, reason codes, hashes, and signatures — never source, logs, or private data. All
operations are local/fixture-based; no real network calls and no real credentials.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse


def create_enterprise_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    """Create a standalone FastAPI app exposing only the enterprise API (for tests/self-hosting)."""
    app = FastAPI(title="CodeTrials Enterprise API")
    register_enterprise_api(app, repo_root, token=token)
    return app


def register_enterprise_api(app: FastAPI, repo_root: Path, *, token: str | None = None) -> None:
    """Register v1 Enterprise JSON API endpoints on an existing app."""
    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_ENTERPRISE_API_TOKEN")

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

    @app.get("/api/enterprise/v1/health")
    async def enterprise_api_health() -> JSONResponse:
        from codetrials.enterprise.health import load_health

        return JSONResponse(cast("dict[str, Any]", load_health(root)))

    @app.post("/api/enterprise/v1/init")
    async def enterprise_api_init(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.enterprise.config import default_config, render_config
        from codetrials.enterprise.store import init_layout, load_latest, save_latest

        init_layout(root)
        if load_latest(root, "enterprise-config.yaml") is None:
            save_latest(root, "enterprise-config.yaml", render_config(default_config()))
        return JSONResponse({"state": "enterprise_ready", "initialized": True})

    @app.get("/api/enterprise/v1/status")
    async def enterprise_api_status() -> JSONResponse:
        from codetrials.enterprise.store import status_summary

        return JSONResponse(cast("dict[str, Any]", status_summary(root)))

    @app.get("/api/enterprise/v1/integrations")
    async def enterprise_api_integrations() -> JSONResponse:
        from codetrials.enterprise.reasons import INTEGRATION_CATEGORIES, PRIORITY_INTEGRATIONS

        return JSONResponse({
            "integration_categories": list(INTEGRATION_CATEGORIES),
            "priority_integrations": sorted(PRIORITY_INTEGRATIONS),
        })

    @app.post("/api/enterprise/v1/inventory/build")
    async def enterprise_api_inventory_build(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.enterprise.inventory import build_inventory, load_inputs
        from codetrials.enterprise.store import save_latest

        inventory = build_inventory(load_inputs(root))
        save_latest(root, "enterprise-inventory.json", inventory)
        return JSONResponse(cast("dict[str, Any]", inventory))

    @app.get("/api/enterprise/v1/inventory")
    async def enterprise_api_inventory() -> JSONResponse:
        from codetrials.enterprise.store import load_latest

        inventory = load_latest(root, "enterprise-inventory.json")
        return JSONResponse(cast("dict[str, Any]", inventory) if isinstance(inventory, dict)
                            else {"coverage": "empty"})

    @app.post("/api/enterprise/v1/policy/evaluate")
    async def enterprise_api_policy_evaluate(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.enterprise.policy import explain_policy, is_valid_policy, profile_policy

        body = await _json(request)
        profile = str(body.get("profile", "github-mcp-ci"))
        from codetrials.enterprise.reasons import POLICY_PROFILES

        if profile not in POLICY_PROFILES:
            raise HTTPException(status_code=400, detail="unknown profile")
        policy = profile_policy(profile)
        return JSONResponse({
            "valid": is_valid_policy(policy),
            "explanation": explain_policy(policy),
            "policy": policy,
        })

    @app.post("/api/enterprise/v1/evaluate-events")
    async def enterprise_api_evaluate_events(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.enterprise.evaluate import evaluate_events
        from codetrials.enterprise.policy import profile_policy

        body = await _json(request)
        profile = str(body.get("profile", "github-mcp-ci"))
        from codetrials.enterprise.reasons import POLICY_PROFILES

        policy = profile_policy(profile) if profile in POLICY_PROFILES else None
        evaluation = evaluate_events(
            github_agents=cast("dict[str, Any] | None", body.get("github_agents")),
            mcp_inventory=cast("dict[str, Any] | None", body.get("mcp_inventory")),
            ci_events=cast("dict[str, Any] | None", body.get("ci_events")),
            policy=policy)
        return JSONResponse(cast("dict[str, Any]", evaluation))

    @app.get("/api/enterprise/v1/audit-log")
    async def enterprise_api_audit_log() -> JSONResponse:
        from codetrials.enterprise.audit_log import parse_jsonl, summarize
        from codetrials.enterprise.store import load_latest

        audit = load_latest(root, "audit-log.jsonl")
        if not isinstance(audit, str):
            return JSONResponse({"event_count": 0, "chain_valid": False})
        return JSONResponse(cast("dict[str, Any]", summarize(parse_jsonl(audit))))

    @app.post("/api/enterprise/v1/proof/verify")
    async def enterprise_api_proof_verify(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.enterprise.proof import proof_from_dict, verify_proof

        body = await _json(request)
        proof = proof_from_dict(body)
        return JSONResponse({"valid": verify_proof(proof), "proof_id": proof.proof_id})
