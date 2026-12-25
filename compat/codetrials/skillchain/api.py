# pyright: reportUnusedFunction=false, reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false, reportUnknownVariableType=false
"""Skillchain exposed as a local/self-hostable HTTP service (Phase 27).

Create/list/show packages, run conformance/scan/compatibility/sandbox, sign/verify, publish, plan
installs, verify install proofs, list/create advisories, and fetch metrics. Optional bearer-token
auth and an in-memory rate limit. Responses carry only categories, buckets, decisions, reason codes,
hashes, and signatures. All operations are local/fixture-based; no real network calls.
"""

from __future__ import annotations

import os
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse


def register_skillchain_api(app: FastAPI, repo_root: Path, *, token: str | None = None) -> None:
    """Register v1 Skillchain JSON API endpoints on an existing app."""
    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_SKILLCHAIN_API_TOKEN")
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

    def _load(name: str) -> dict[str, Any] | None:
        from codetrials.skillchain.store import load_latest

        record = load_latest(root, name)
        return cast("dict[str, Any]", record) if isinstance(record, dict) else None

    def _demo_package() -> Any:
        from codetrials.skillchain.demo_fixture import build_demo_fixture

        return build_demo_fixture("verified-playbook-registry").package

    @app.get("/api/skillchain/v1/health")
    async def skillchain_health() -> JSONResponse:
        return JSONResponse({"status": "ok"})

    @app.post("/api/skillchain/v1/packages")
    async def skillchain_create_package(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.skillchain.skill_md import create_package_from_skill

        payload = cast("dict[str, Any]", await request.json())
        text = str(payload.get("skill_md", ""))
        if not text:
            raise HTTPException(status_code=400, detail="skill_md required")
        package = create_package_from_skill(
            text, name=str(payload.get("name", "")), require_frontmatter=False)
        return JSONResponse({"package": package.public_metadata()})

    @app.get("/api/skillchain/v1/packages")
    async def skillchain_list_packages(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.skillchain.store import list_records

        return JSONResponse({"packages": list_records(root, "packages")})

    @app.get("/api/skillchain/v1/packages/{package_id}")
    async def skillchain_show_package(
        package_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        manifest = _load("package-manifest.json")
        if manifest is None:
            raise HTTPException(status_code=404, detail="no package")
        return JSONResponse({"manifest": manifest})

    def _artifacts() -> Any:
        from codetrials.skillchain.pipeline import run_pipeline

        return run_pipeline(_demo_package(), repo_root=root)

    @app.post("/api/skillchain/v1/packages/{package_id}/conformance")
    async def skillchain_conformance(
        package_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        return JSONResponse({"conformance": _artifacts().conformance})

    @app.post("/api/skillchain/v1/packages/{package_id}/scan")
    async def skillchain_scan(
        package_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        return JSONResponse({"scan_result": _artifacts().scan})

    @app.post("/api/skillchain/v1/packages/{package_id}/compatibility")
    async def skillchain_compatibility(
        package_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        return JSONResponse({"compatibility": _artifacts().compatibility})

    @app.post("/api/skillchain/v1/packages/{package_id}/sandbox")
    async def skillchain_sandbox(
        package_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        return JSONResponse({"sandbox_validation": _artifacts().sandbox_validation})

    @app.post("/api/skillchain/v1/packages/{package_id}/sign")
    async def skillchain_sign(
        package_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.skillchain.provenance import sign_package

        return JSONResponse({"signature": sign_package(_demo_package())})

    @app.post("/api/skillchain/v1/packages/{package_id}/verify")
    async def skillchain_verify(
        package_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.skillchain.provenance import sign_package, verify_package

        package = _demo_package()
        return JSONResponse({"verification": verify_package(package, sign_package(package))})

    @app.post("/api/skillchain/v1/registry/publish")
    async def skillchain_registry_publish(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.skillchain.registry import init_registry, publish_package

        registry = init_registry(root / ".codetrials" / "skillchain" / "registry")
        entry = publish_package(_demo_package(), registry, confirm=True, override=True)
        return JSONResponse({"registry_entry": entry.to_dict()})

    @app.post("/api/skillchain/v1/install-plan")
    async def skillchain_install_plan(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.skillchain.install import plan_install

        return JSONResponse({"install_plan": plan_install(_demo_package(), root).to_dict()})

    @app.post("/api/skillchain/v1/install-proof/verify")
    async def skillchain_install_proof_verify(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.skillchain.install_proof import (
            install_proof_from_dict,
            verify_install_proof,
        )

        try:
            payload = cast("dict[str, Any]", await request.json())
        except Exception:
            payload = {}
        if not payload:
            payload = _load("install-proof.json") or {}
        verified = verify_install_proof(install_proof_from_dict(payload))
        return JSONResponse({"verified": verified})

    @app.get("/api/skillchain/v1/advisories")
    async def skillchain_list_advisories(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.skillchain.advisory import list_advisories

        return JSONResponse({"advisories": [a.to_dict() for a in list_advisories(root)]})

    @app.post("/api/skillchain/v1/advisories")
    async def skillchain_create_advisory(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.skillchain.advisory import create_advisory

        payload = cast("dict[str, Any]", await request.json())
        advisory = create_advisory(
            package=str(payload.get("package", "")),
            reason=str(payload.get("reason", "unsafe-permission")))
        return JSONResponse({"advisory": advisory.to_dict()})

    @app.get("/api/skillchain/v1/metrics")
    async def skillchain_metrics(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.skillchain.metrics import compute_metrics

        return JSONResponse(compute_metrics(root))


def create_skillchain_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    """Create a standalone Skillchain API app."""
    app = FastAPI(title="CodeTrials Verified Agent Skillchain API", version="1.0.0")
    register_skillchain_api(app, repo_root, token=token)
    return app
