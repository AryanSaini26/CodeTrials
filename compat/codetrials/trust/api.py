# pyright: reportUnusedFunction=false, reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false, reportUnknownVariableType=false
"""Agent Trust Center exposed as a local/self-hostable HTTP service (Phase 29).

Evidence index, inventory, controls, frameworks, score, gaps, questionnaire, center, proofs, and
metrics. Optional bearer-token auth. Responses carry only categories, buckets, decisions, reason
codes, hashes, and signatures — never payloads or private data. Local/fixture; no network.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse


def create_trust_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    app = FastAPI(title="CodeTrials Agent Trust Center API")
    register_trust_api(app, repo_root, token=token)
    return app


def register_trust_api(app: FastAPI, repo_root: Path, *, token: str | None = None) -> None:
    """Register v1 Trust Center JSON API endpoints on an existing app."""
    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_TRUST_API_TOKEN")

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

    def _latest(name: str) -> dict[str, Any]:
        from codetrials.trust.store import load_latest

        raw = load_latest(root, name)
        return cast("dict[str, Any]", raw) if isinstance(raw, dict) else {}

    @app.post("/api/trust/v1/evidence/index")
    async def trust_api_evidence_index(
        authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.trust.evidence import index_evidence
        from codetrials.trust.store import save_latest

        index = index_evidence(root, root / ".codetrials")
        save_latest(root, "evidence-index.json", index)
        return JSONResponse(cast("dict[str, Any]", index))

    @app.get("/api/trust/v1/evidence")
    async def trust_api_evidence() -> JSONResponse:
        return JSONResponse(_latest("evidence-index.json"))

    @app.post("/api/trust/v1/inventory/build")
    async def trust_api_inventory_build(
        authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.trust.inventory import build_inventory
        from codetrials.trust.store import save_latest

        inventory = build_inventory(_latest("evidence-index.json"))
        save_latest(root, "governance-inventory.json", inventory)
        return JSONResponse(cast("dict[str, Any]", inventory))

    @app.get("/api/trust/v1/inventory")
    async def trust_api_inventory() -> JSONResponse:
        return JSONResponse(_latest("governance-inventory.json"))

    @app.get("/api/trust/v1/controls")
    async def trust_api_controls() -> JSONResponse:
        from codetrials.trust.controls import export_library

        return JSONResponse(cast("dict[str, Any]", export_library()))

    @app.post("/api/trust/v1/controls/evaluate")
    async def trust_api_controls_evaluate(
        authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.trust.control_eval import evaluate_controls
        from codetrials.trust.store import save_latest

        artifact = evaluate_controls(_latest("evidence-index.json"),
                                     _latest("evidence-freshness.json"))
        save_latest(root, "control-evaluation.json", artifact)
        return JSONResponse(cast("dict[str, Any]", artifact))

    @app.get("/api/trust/v1/frameworks")
    async def trust_api_frameworks() -> JSONResponse:
        from codetrials.trust.frameworks import export_library

        return JSONResponse(cast("dict[str, Any]", export_library()))

    @app.post("/api/trust/v1/frameworks/map")
    async def trust_api_frameworks_map(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.trust.framework_map import map_framework
        from codetrials.trust.store import save_latest

        body = await _json(request)
        framework = str(body.get("framework", "iso-42001"))
        try:
            mapping = map_framework(framework, _latest("control-evaluation.json"))
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        save_latest(root, "framework-map.json", mapping)
        return JSONResponse(cast("dict[str, Any]", mapping))

    @app.get("/api/trust/v1/score")
    async def trust_api_score() -> JSONResponse:
        from codetrials.trust.score import score_trust
        from codetrials.trust.store import save_latest

        score = score_trust(
            _latest("control-evaluation.json"),
            inventory_coverage=_latest("inventory-coverage.json"),
            freshness=_latest("evidence-freshness.json"),
            framework_map=_latest("framework-map.json"))
        save_latest(root, "trust-score.json", score)
        return JSONResponse(cast("dict[str, Any]", score))

    @app.get("/api/trust/v1/gaps")
    async def trust_api_gaps() -> JSONResponse:
        from codetrials.trust.gaps import analyze_gaps

        analysis = analyze_gaps(
            _latest("control-evaluation.json"),
            inventory=_latest("governance-inventory.json"),
            freshness=_latest("evidence-freshness.json"))
        return JSONResponse(cast("dict[str, Any]", analysis))

    @app.post("/api/trust/v1/questionnaire")
    async def trust_api_questionnaire(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.trust.answer import answer_questionnaire
        from codetrials.trust.questionnaire import generate_questionnaire

        body = await _json(request)
        profile = str(body.get("profile", "customer-security-review"))
        try:
            questionnaire = generate_questionnaire(profile)
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        answers = answer_questionnaire(questionnaire, _latest("control-evaluation.json"))
        return JSONResponse(cast("dict[str, Any]", answers))

    @app.post("/api/trust/v1/center")
    async def trust_api_center(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.trust.center import build_center_data
        from codetrials.trust.store import save_latest

        artifacts: dict[str, Any] = {
            name: _latest(name) for name in (
                "control-evaluation.json", "trust-score.json", "framework-map.json",
                "gap-analysis.json", "governance-inventory.json")}
        data = build_center_data(artifacts)
        from codetrials.trust.center import render_html

        save_latest(root, "trust-center.html", render_html(data))
        return JSONResponse(cast("dict[str, Any]", data))

    @app.get("/api/trust/v1/proofs/{proof_id}")
    async def trust_api_proof(proof_id: str) -> JSONResponse:
        return JSONResponse(_latest("trust-proof.json"))

    @app.post("/api/trust/v1/proofs/{proof_id}/verify")
    async def trust_api_proof_verify(
        proof_id: str, request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.trust.proof import proof_from_dict, verify_proof

        body = await _json(request)
        proof = proof_from_dict(body)
        return JSONResponse({"valid": verify_proof(proof), "proof_id": proof.proof_id})

    @app.get("/api/trust/v1/metrics")
    async def trust_api_metrics() -> JSONResponse:
        from codetrials.trust.metrics import build_metrics

        return JSONResponse(cast("dict[str, Any]", build_metrics(root)))
