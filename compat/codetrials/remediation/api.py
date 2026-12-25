# pyright: reportUnusedFunction=false, reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false, reportUnknownVariableType=false
"""Verified Remediation Factory exposed as a local/self-hostable HTTP service.

Import findings, verify exploitability, plan, run a kernel-backed patch attempt, verify the
patch, and fetch/verify the remediation proof. Optional bearer-token auth, an in-memory rate
limit, and a FastAPI-generated OpenAPI spec at ``/openapi.json``. Responses carry only
categories, buckets, hashes, decisions, and reason codes — never source, paths, or secrets.
"""

from __future__ import annotations

import os
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse


def create_remediation_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_REMEDIATION_TOKEN")
    hits: dict[str, list[float]] = defaultdict(list)
    app = FastAPI(title="CodeTrials Verified Remediation API", version="1.0.0")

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

    def _finding(finding_id: str):  # type: ignore[no-untyped-def]
        from codetrials.remediation import finding_from_dict
        from codetrials.remediation.store import load_record

        record = load_record(root, "findings", finding_id)
        if record is None:
            raise HTTPException(status_code=404, detail="no such finding")
        return finding_from_dict(cast("dict[str, Any]", record))

    @app.get("/api/remediation/v1/health")
    async def health() -> JSONResponse:
        return JSONResponse({"status": "ok"})

    @app.post("/api/remediation/v1/import")
    async def import_endpoint(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.remediation.importers import ImportError_, import_findings
        from codetrials.remediation.store import init_layout, save_record

        payload = cast("dict[str, Any]", await request.json())
        fmt = str(payload.get("format", ""))
        path = Path(str(payload.get("path", "")))
        try:
            findings = import_findings(fmt, path)
        except ImportError_ as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        init_layout(root)
        for finding in findings:
            save_record(root, "findings", finding.finding_id, finding.to_dict())
        return JSONResponse({"imported": len(findings),
                             "findings": [f.to_public_dict() for f in findings]})

    @app.get("/api/remediation/v1/findings")
    async def list_findings() -> JSONResponse:
        from codetrials.remediation import finding_from_dict
        from codetrials.remediation.store import list_records

        return JSONResponse([
            finding_from_dict(cast("dict[str, Any]", r)).to_public_dict()
            for r in list_records(root, "findings")
        ])

    @app.get("/api/remediation/v1/findings/{finding_id}")
    async def get_finding(finding_id: str) -> JSONResponse:
        return JSONResponse(_finding(finding_id).to_public_dict())

    @app.post("/api/remediation/v1/findings/{finding_id}/verify")
    async def verify_endpoint(
        finding_id: str, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.remediation.exploitability import verify_finding
        from codetrials.remediation.store import save_record

        proof = verify_finding(_finding(finding_id), generate_regression_test=True)
        save_record(root, "exploitability", finding_id, proof.to_dict())
        return JSONResponse(proof.to_dict())

    @app.post("/api/remediation/v1/findings/{finding_id}/plan")
    async def plan_endpoint(
        finding_id: str, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.remediation.planner import compile_plan
        from codetrials.remediation.store import save_record

        plan = compile_plan(_finding(finding_id))
        save_record(root, "plans", finding_id, plan.to_dict())
        return JSONResponse(plan.to_dict())

    @app.post("/api/remediation/v1/findings/{finding_id}/attempt")
    async def attempt_endpoint(
        finding_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.remediation.workflows.engine import run_remediation
        from codetrials.remediation.workflows.patches import safe_patch_for

        finding = _finding(finding_id)
        payload = cast("dict[str, Any]", await request.json())
        scenario = str(payload.get("scenario", "safe"))
        patch = safe_patch_for(finding) if scenario == "safe" else ""
        result = run_remediation(root, finding, scenario=scenario, patch_diff=patch)
        return JSONResponse(result.attempt.to_dict())

    @app.post("/api/remediation/v1/findings/{finding_id}/verify-patch")
    async def verify_patch_endpoint(
        finding_id: str, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.remediation.store import load_record

        record = load_record(root, "verification", finding_id)
        if record is None:
            raise HTTPException(status_code=404, detail="run attempt first")
        return JSONResponse(cast("dict[str, Any]", record))

    @app.get("/api/remediation/v1/findings/{finding_id}/proof")
    async def proof_endpoint(finding_id: str) -> JSONResponse:
        from codetrials.remediation.proof import (
            RemediationProofError,
            build_remediation_proof,
            verify_remediation_proof,
        )

        try:
            proof = build_remediation_proof(root, finding_id)
        except RemediationProofError as error:
            raise HTTPException(status_code=404, detail=str(error)) from error
        return JSONResponse({"verified": verify_remediation_proof(proof), **proof.to_dict()})

    @app.post("/api/remediation/v1/proofs/{finding_id}/verify")
    async def proof_verify_endpoint(finding_id: str) -> JSONResponse:
        from codetrials.remediation.proof import (
            build_remediation_proof,
            verify_remediation_proof,
        )

        proof = build_remediation_proof(root, finding_id)
        return JSONResponse({"proof_id": proof.proof_id,
                             "verified": verify_remediation_proof(proof),
                             "decision": proof.decision})

    @app.get("/api/remediation/v1/metrics")
    async def metrics_endpoint() -> JSONResponse:
        from codetrials.remediation.metrics import compute_metrics

        return JSONResponse(compute_metrics(root))

    return app
