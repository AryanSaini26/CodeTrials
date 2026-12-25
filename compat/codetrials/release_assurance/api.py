# pyright: reportUnusedFunction=false, reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false, reportUnknownVariableType=false
"""AI Release Assurance Control Plane exposed as a local/self-hostable HTTP service.

Collect evidence, build candidates, profile risk, generate plans, evaluate the gate, attest,
replay telemetry, and fetch outcomes. Optional bearer-token auth, an in-memory rate limit, and
an OpenAPI spec at ``/openapi.json``. Responses carry only categories, buckets, decisions,
reason codes, hashes, and signatures — never source, paths, logs, or production identifiers.
"""

from __future__ import annotations

import os
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse


def create_release_assurance_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_RELEASE_TOKEN")
    hits: dict[str, list[float]] = defaultdict(list)
    app = FastAPI(title="CodeTrials AI Release Assurance API", version="1.0.0")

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
        from codetrials.release_assurance.store import load_latest

        record = load_latest(root, name)
        return cast("dict[str, Any]", record) if isinstance(record, dict) else None

    @app.get("/api/release-assurance/v1/health")
    async def health() -> JSONResponse:
        return JSONResponse({"status": "ok"})

    @app.post("/api/release-assurance/v1/collect")
    async def collect(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        _check_rate(request)
        from codetrials.release_assurance.collect import collect_from_payload, pr_header
        from codetrials.release_assurance.model import build_candidate
        from codetrials.release_assurance.store import (
            init_layout,
            repo_ref_hash,
            save_latest,
            save_record,
        )

        payload = cast("dict[str, Any]", await request.json())
        context = collect_from_payload(payload)
        header = pr_header(payload)
        init_layout(root)
        save_latest(root, "collected-evidence.json", context.to_dict())
        save_latest(root, "pr-header.json", header)
        candidate = build_candidate(header, context.context_hash, repo_ref_hash(root))
        save_latest(root, "release-candidate.json", candidate.to_dict())
        save_record(root, "releases", candidate.release_candidate_id, candidate.to_dict())
        return JSONResponse({"candidate": candidate.to_dict(), "evidence": context.to_dict()})

    @app.get("/api/release-assurance/v1/candidates")
    async def list_candidates() -> JSONResponse:
        from codetrials.release_assurance.store import list_records

        records = [r for r in list_records(root, "releases")
                   if isinstance(r, dict) and "change_type" in r]
        return JSONResponse(cast("list[Any]", records))

    @app.get("/api/release-assurance/v1/candidates/{candidate_id}")
    async def get_candidate(candidate_id: str) -> JSONResponse:
        from codetrials.release_assurance.store import load_record

        record = load_record(root, "releases", candidate_id)
        if not isinstance(record, dict):
            raise HTTPException(status_code=404, detail="no such candidate")
        return JSONResponse(cast("dict[str, Any]", record))

    @app.post("/api/release-assurance/v1/candidates/{candidate_id}/risk-profile")
    async def risk_profile(
        candidate_id: str, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.release_assurance.blast_radius import build_blast_radius
        from codetrials.release_assurance.risk_profile import build_risk_profile
        from codetrials.release_assurance.service_map import build_service_map
        from codetrials.release_assurance.store import save_latest

        candidate = _load("release-candidate.json")
        evidence = _load("collected-evidence.json")
        header = _load("pr-header.json")
        if candidate is None or evidence is None or header is None:
            raise HTTPException(status_code=400, detail="run collect first")
        blast = build_blast_radius(header, build_service_map(header).to_dict())
        save_latest(root, "blast-radius.json", blast.to_dict())
        profile = build_risk_profile(candidate, evidence, blast.to_dict())
        save_latest(root, "risk-profile.json", profile.to_dict())
        return JSONResponse(profile.to_dict())

    @app.post("/api/release-assurance/v1/candidates/{candidate_id}/plan")
    async def plan(
        candidate_id: str, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.release_assurance.plan import build_plan
        from codetrials.release_assurance.policy import compile_policy
        from codetrials.release_assurance.store import save_latest

        profile = _load("risk-profile.json")
        if profile is None:
            raise HTTPException(status_code=400, detail="run risk-profile first")
        release_plan = build_plan(profile, compile_policy(root))
        save_latest(root, "release-plan.json", release_plan.to_dict())
        return JSONResponse(release_plan.to_dict())

    @app.post("/api/release-assurance/v1/candidates/{candidate_id}/gate")
    async def gate(
        candidate_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.release_assurance.gate import evaluate_gate
        from codetrials.release_assurance.store import save_latest, save_record

        candidate = _load("release-candidate.json")
        evidence = _load("collected-evidence.json")
        profile = _load("risk-profile.json")
        release_plan = _load("release-plan.json")
        header = _load("pr-header.json")
        if candidate is None or evidence is None or profile is None or release_plan is None:
            raise HTTPException(status_code=400, detail="run collect, risk-profile, plan first")
        rollback_available = bool(header.get("rollback_available")) if header else False
        result = evaluate_gate(candidate, evidence, profile, release_plan,
                               mode="enforce", rollback_available=rollback_available)
        save_latest(root, "gate-result.json", result.to_dict())
        save_record(root, "releases", result.gate_result_id, result.to_dict())
        return JSONResponse(result.to_dict())

    @app.post("/api/release-assurance/v1/candidates/{candidate_id}/attest")
    async def attest(
        candidate_id: str, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.release_assurance.attestation import (
            AttestationError,
            build_release_attestation,
            verify_release_attestation,
        )
        from codetrials.release_assurance.store import save_latest, save_record

        try:
            attestation = build_release_attestation(
                candidate=_load("release-candidate.json"),
                evidence=_load("collected-evidence.json"),
                risk_profile=_load("risk-profile.json"),
                blast_radius=_load("blast-radius.json"),
                plan=_load("release-plan.json"),
                gate_result=_load("gate-result.json"),
                monitor_pack=None,
                outcome=_load("outcome.json"),
                rollback_plan=_load("rollback-plan.json"),
            )
        except AttestationError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        save_latest(root, "release-attestation.json", attestation.to_dict())
        save_record(root, "attestations", attestation.attestation_id, attestation.to_dict())
        return JSONResponse({"verified": verify_release_attestation(attestation),
                             **attestation.to_dict()})

    @app.post("/api/release-assurance/v1/attestations/{attestation_id}/verify")
    async def verify_attestation(attestation_id: str) -> JSONResponse:
        from codetrials.release_assurance.attestation import (
            attestation_from_dict,
            verify_release_attestation,
        )

        record = _load("release-attestation.json")
        if record is None:
            raise HTTPException(status_code=404, detail="no attestation")
        attestation = attestation_from_dict(record)
        return JSONResponse({"attestation_id": attestation.attestation_id,
                             "verified": verify_release_attestation(attestation),
                             "decision": attestation.decision})

    @app.post("/api/release-assurance/v1/telemetry/replay")
    async def telemetry_replay(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.release_assurance.store import init_layout, save_latest
        from codetrials.release_assurance.telemetry import parse_telemetry

        payload = cast("dict[str, Any]", await request.json())
        summary = parse_telemetry(payload)
        init_layout(root)
        save_latest(root, "telemetry-summary.json", summary.to_dict())
        return JSONResponse(summary.to_dict())

    @app.get("/api/release-assurance/v1/outcomes/{candidate_id}")
    async def get_outcome(candidate_id: str) -> JSONResponse:
        from codetrials.release_assurance.outcome import evaluate_outcome
        from codetrials.release_assurance.store import save_latest

        telemetry = _load("telemetry-summary.json") or {}
        candidate = _load("release-candidate.json")
        cand_id = str(candidate.get("release_candidate_id", "latest")) if candidate else "latest"
        outcome = evaluate_outcome(telemetry, candidate_id=cand_id)
        save_latest(root, "outcome.json", outcome.to_dict())
        return JSONResponse(outcome.to_dict())

    @app.get("/api/release-assurance/v1/metrics")
    async def metrics() -> JSONResponse:
        from codetrials.release_assurance.metrics import compute_metrics

        return JSONResponse(compute_metrics(root))

    return app
