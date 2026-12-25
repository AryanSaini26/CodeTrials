# pyright: reportUnusedFunction=false, reportUnknownArgumentType=false, reportUnknownMemberType=false
"""Local source-free Agentic Change Assurance API (v3.3)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

from codetrials.change.common import find_forbidden_keys, hash_obj

CHANGE_API_VERSION = "3.3"


def create_change_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    """Create a standalone Agentic Change Assurance API."""

    app = FastAPI(title="CodeTrials Agentic Change Assurance API")
    register_change_api(app, repo_root, token=token)
    return app


def register_change_api(app: FastAPI, repo_root: Path, *, token: str | None = None) -> None:
    """Register v1 Agentic Change Assurance JSON API endpoints on an existing app."""

    from codetrials.change import store

    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_CHANGE_API_TOKEN")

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
        data = cast("dict[str, Any]", payload)
        issues = find_forbidden_keys(data)
        if issues:
            raise HTTPException(
                status_code=400,
                detail=(
                    "request contains forbidden private fields: "
                    f"{', '.join(sorted(set(issues)))}"
                ),
            )
        return data

    def _assert_public_safe(payload: dict[str, Any]) -> dict[str, Any]:
        issues = find_forbidden_keys(payload)
        if issues:
            raise HTTPException(
                status_code=500,
                detail=f"change API generated non-public fields: {', '.join(sorted(set(issues)))}",
            )
        return payload

    def _artifact_response(
        *,
        state: str,
        artifact: str,
        name: str,
        payload: object,
        extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        store.save_latest(root, name, payload)
        body: dict[str, Any] = {
            "schema_version": CHANGE_API_VERSION,
            "state": state,
            "artifact": artifact,
            "artifact_hash": hash_obj(payload),
            "label": "local_demo",
            "privacy": "source-free API response; artifact bodies are bucketed and public-safe",
        }
        if extra:
            body.update(extra)
        return _assert_public_safe(body)

    def _load_artifacts() -> dict[str, object]:
        names = (
            "change-record.json",
            "scanner-evidence.json",
            "agentic-context.json",
            "coactive-change-risk.json",
            "change-policy-decision.json",
            "change-evidence-bundle.json",
            "agentic-change-provenance.json",
            "change-assurance-report.html",
        )
        return {
            name: value
            for name in names
            if (value := store.load_latest(root, name)) is not None
        }

    @app.get("/api/change/v1/health")
    async def change_api_health(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        return JSONResponse(
            _assert_public_safe(
                {
                    "schema_version": CHANGE_API_VERSION,
                    "status": "ok",
                    "label": "local_demo",
                    "privacy": "source-free health response",
                }
            )
        )

    @app.post("/api/change/v1/record")
    async def change_api_record(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.change.record import ingest_fixture

        body = await _json(request)
        record = ingest_fixture(body)
        return JSONResponse(
            _artifact_response(
                state="change_record_ready",
                artifact="change_record",
                name="change-record.json",
                payload=record,
                extra={"change_id": record["change_id"], "change_hash": record["change_hash"]},
            )
        )

    @app.post("/api/change/v1/scanner-evidence")
    async def change_api_scanner(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.change.scanner import ingest_fixture

        body = await _json(request)
        evidence = ingest_fixture(body)
        return JSONResponse(
            _artifact_response(
                state=str(evidence["state"]),
                artifact="scanner_evidence",
                name="scanner-evidence.json",
                payload=evidence,
                extra={
                    "scanner_count": evidence["scanner_count"],
                    "overall_status_bucket": evidence["overall_status_bucket"],
                },
            )
        )

    @app.post("/api/change/v1/context/link")
    async def change_api_context(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.change.context import link_from_base

        body = await _json(request)
        change_hash = str(body.get("change_hash", ""))
        context = link_from_base(root / ".codetrials", change_hash=change_hash)
        return JSONResponse(
            _artifact_response(
                state=str(context["state"]),
                artifact="agentic_context",
                name="agentic-context.json",
                payload=context,
                extra={"linked_area_count": context["linked_area_count"]},
            )
        )

    @app.post("/api/change/v1/conflicts/analyze")
    async def change_api_conflicts(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.change.conflicts import analyze_conflicts

        body = await _json(request)
        conflicts = analyze_conflicts(body)
        return JSONResponse(
            _artifact_response(
                state=str(conflicts["state"]),
                artifact="coactive_change_risk",
                name="coactive-change-risk.json",
                payload=conflicts,
                extra={"overall_conflict_risk_bucket": conflicts["overall_conflict_risk_bucket"]},
            )
        )

    @app.post("/api/change/v1/policy/evaluate")
    async def change_api_policy(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.change.policy import evaluate_policy

        record = cast("dict[str, object] | None", store.load_latest(root, "change-record.json"))
        scanner = cast("dict[str, object] | None", store.load_latest(root, "scanner-evidence.json"))
        context = cast("dict[str, object] | None", store.load_latest(root, "agentic-context.json"))
        conflicts = cast(
            "dict[str, object] | None",
            store.load_latest(root, "coactive-change-risk.json"),
        )
        decision = evaluate_policy(record, scanner, context, conflicts)
        return JSONResponse(
            _artifact_response(
                state=str(decision["state"]),
                artifact="change_policy_decision",
                name="change-policy-decision.json",
                payload=decision,
                extra={
                    "recommendation": decision["recommendation"],
                    "decision_state": decision["decision_state"],
                },
            )
        )

    @app.post("/api/change/v1/evidence/build")
    async def change_api_evidence(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.change.evidence import build_bundle

        bundle = build_bundle(_load_artifacts())
        return JSONResponse(
            _artifact_response(
                state=str(bundle["state"]),
                artifact="change_evidence_bundle",
                name="change-evidence-bundle.json",
                payload=bundle,
                extra={"recommendation": bundle["recommendation"]},
            )
        )

    @app.post("/api/change/v1/provenance/export")
    async def change_api_provenance(
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.change.provenance import export_provenance

        provenance = export_provenance(_load_artifacts())
        return JSONResponse(
            _artifact_response(
                state=str(provenance["state"]),
                artifact="agentic_change_provenance",
                name="agentic-change-provenance.json",
                payload=provenance,
                extra={"policy_decision": provenance["policy_decision"]},
            )
        )

    @app.post("/api/change/v1/proof/verify")
    async def change_api_proof_verify(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.change.proof import proof_from_dict, verify_proof

        body = await _json(request)
        proof = proof_from_dict(body)
        valid = verify_proof(proof)
        return JSONResponse(
            _assert_public_safe(
                {
                    "schema_version": CHANGE_API_VERSION,
                    "state": "change_proof_valid" if valid else "change_proof_invalid",
                    "proof_id": proof.proof_id,
                    "valid": valid,
                    "label": "local_demo",
                    "privacy": "source-free proof verification response",
                }
            )
        )

    @app.get("/api/change/v1/report")
    async def change_api_report(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.change.report import build_report_data

        data = build_report_data(_load_artifacts(), proof_valid=None)
        return JSONResponse(
            _assert_public_safe(
                {
                    "schema_version": CHANGE_API_VERSION,
                    "state": "change_report_ready",
                    "label": "local_demo",
                    "privacy": "source-free report projection; rendered body omitted",
                    "report": data,
                }
            )
        )

    @app.get("/api/change/v1/recommendation")
    async def change_api_recommendation(
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        decision = cast(
            "dict[str, object] | None",
            store.load_latest(root, "change-policy-decision.json"),
        )
        recommendation = str(
            (decision or {}).get("recommendation", "insufficient_evidence")
        )
        return JSONResponse(
            _assert_public_safe(
                {
                    "schema_version": CHANGE_API_VERSION,
                    "state": "change_recommendation_ready",
                    "recommendation": recommendation,
                    "decision_state": str(
                        (decision or {}).get("decision_state", "change_insufficient_evidence")
                    ),
                    "label": "local_demo",
                    "privacy": "source-free recommendation response",
                }
            )
        )
