# pyright: reportUnusedFunction=false
"""Local source-free Assessment API (Phase 20).

Exposes ``/api/assessment/v1/*`` endpoints that validate scope, plan/diagnose connections, run the
assessment over available v3.x module proofs, collect and review findings, build the remediation
roadmap, package evidence, verify the assessment proof, and render buyer-ready reports/summaries.
Every response passes the forbidden-key guard before serialization. No endpoint makes a live
external call, opens a ticket, auto-remediates, or runs Docker. Responses carry hashes, buckets,
reason codes, and signatures only.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from fastapi import Body, FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse

from codetrials.pilot_appliance import store
from codetrials.pilot_appliance.common import find_forbidden_keys, hash_obj

ASSESSMENT_API_VERSION = "1.0"


def create_assessment_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    """Create a standalone local Assessment API."""
    app = FastAPI(title="CodeTrials Assessment API", version=ASSESSMENT_API_VERSION)
    register_assessment_api(app, repo_root, token=token)
    return app


def _latest(root: Path, name: str) -> object | None:
    return store.ASSESSMENT_STORE.load_latest(root, name)


def _latest_dict(root: Path, name: str) -> dict[str, object] | None:
    return store.latest_dict(store.ASSESSMENT_STORE, root, name)


def register_assessment_api(app: FastAPI, repo_root: Path, *, token: str | None = None) -> None:
    """Register source-free ``/api/assessment/v1/*`` endpoints."""
    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get(
        "CODETRIALS_ASSESSMENT_API_TOKEN")

    def _check_auth(authorization: str | None) -> None:
        if auth_token is None:
            return
        if authorization != f"Bearer {auth_token}":
            raise HTTPException(status_code=401, detail="invalid or missing token")

    def _scope() -> object:
        from codetrials.pilot_appliance.scope import build_scope

        raw = _latest(root, "assessment-scope.yaml")
        return build_scope(raw) if isinstance(raw, str) else None

    @app.post("/api/assessment/v1/scope/validate")
    async def api_scope(
        body: object = Body(default=None),
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.pilot_appliance.scope import validate_scope

        target = body if body is not None else _latest(root, "assessment-scope.yaml")
        result = validate_scope(target)
        return _response(_body("assessment_scope", result, {"validation": result}))

    @app.post("/api/assessment/v1/connect/plan")
    async def api_connect_plan(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.pilot_appliance.connect import build_connection_plan

        plan = build_connection_plan(root, _scope())
        store.ASSESSMENT_STORE.save_latest(root, "connection-plan.json", plan)
        return _response(_body("assessment_connect_plan", plan, {"plan": plan}))

    @app.post("/api/assessment/v1/connect/doctor")
    async def api_connect_doctor(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.pilot_appliance.connect import build_connection_doctor

        doctor = build_connection_doctor(root, _scope())
        store.ASSESSMENT_STORE.save_latest(root, "connection-doctor.json", doctor)
        return _response(_body("assessment_connect_doctor", doctor, {"doctor": doctor}))

    @app.post("/api/assessment/v1/run")
    async def api_run(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.pilot_appliance.run import run_assessment

        run = run_assessment(
            root, scope=_scope(), connection_plan=_latest_dict(root, "connection-plan.json"))
        store.ASSESSMENT_STORE.save_latest(root, "assessment-run.json", run)
        return _response(_body("assessment_run", run, {"run": run}))

    @app.post("/api/assessment/v1/findings/collect")
    async def api_findings(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.pilot_appliance.findings import collect_findings

        findings = collect_findings(root, run=_latest_dict(root, "assessment-run.json"))
        store.ASSESSMENT_STORE.save_latest(root, "assessment-findings.json", findings)
        return _response(_body("assessment_findings", findings, {"findings": findings}))

    @app.post("/api/assessment/v1/findings/review")
    async def api_review(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.pilot_appliance.review import build_review_state

        state = build_review_state(_latest_dict(root, "assessment-findings.json"))
        store.ASSESSMENT_STORE.save_latest(root, "finding-review-state.json", state)
        return _response(_body("assessment_review", state, {"review_state": state}))

    @app.post("/api/assessment/v1/remediation/roadmap")
    async def api_roadmap(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.pilot_appliance.remediation import build_roadmap

        roadmap = build_roadmap(_latest_dict(root, "assessment-findings.json"))
        return _response(_body("assessment_remediation", roadmap, {"roadmap": roadmap}))

    @app.post("/api/assessment/v1/evidence/package")
    async def api_evidence(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.pilot_appliance.proof import build_bundle, build_proof

        artifacts: dict[str, object] = {}
        for name in ("assessment-scope.yaml", "connection-plan.json", "assessment-run.json",
                     "assessment-findings.json", "finding-review-state.json",
                     "remediation-roadmap.md"):
            payload = _latest(root, name)
            if payload is not None:
                artifacts[name] = payload
        bundle = build_bundle(artifacts)
        store.ASSESSMENT_STORE.save_latest(root, "assessment-evidence-bundle.json", bundle)
        proof = build_proof(bundle)
        store.ASSESSMENT_STORE.save_latest(root, "assessment-proof.json", proof)
        return _response(_body("assessment_evidence", bundle, {"bundle": bundle, "proof": proof}))

    @app.post("/api/assessment/v1/proof/verify")
    async def api_proof(
        body: object = Body(default=None),
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.pilot_appliance.proof import explain_proof, verify_proof

        proof: object = cast("dict[str, object]", body) if isinstance(body, dict) else (
            _latest_dict(root, "assessment-proof.json") or {})
        verified = verify_proof(proof)
        explanation = explain_proof(proof)
        state = "assessment_proof_valid" if verified else "assessment_proof_invalid"
        return _response(_body(
            "assessment_proof_verification", explanation,
            {"verification": explanation, "verified": verified}, state=state))

    @app.get("/api/assessment/v1/report")
    async def api_report(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        report = _report_model(root)
        return _response(_body("assessment_report", report, {"report": report}))

    @app.get("/api/assessment/v1/executive-summary")
    async def api_executive(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.pilot_appliance.reports import build_executive_summary

        summary = build_executive_summary(_report_model(root))
        return _response(_body("assessment_executive_summary", summary, {"summary": summary}))

    @app.get("/api/assessment/v1/security-review-package")
    async def api_security_review(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.pilot_appliance.security_review import build_package_manifest

        manifest = build_package_manifest()
        return _response(_body("assessment_security_review", manifest, {"manifest": manifest}))

    @app.get("/api/assessment/v1/success-summary")
    async def api_success(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.pilot_appliance.review import review_summary
        from codetrials.pilot_appliance.success import build_success_metrics

        review_state = _latest_dict(root, "finding-review-state.json")
        metrics = build_success_metrics(
            findings=_latest_dict(root, "assessment-findings.json"),
            review_summary=review_summary(review_state) if review_state else None,
            connection_plan=_latest_dict(root, "connection-plan.json"),
            run=_latest_dict(root, "assessment-run.json"),
            proof=_latest_dict(root, "assessment-proof.json"))
        return _response(_body("assessment_success", metrics, {"metrics": metrics}))

    @app.get("/api/assessment/v1/readiness")
    async def api_readiness(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        doctor = store.assessment_doctor(root)
        return _response(_body("assessment_readiness", doctor, {
            "readiness": doctor, "initialized": doctor.get("initialized", False)}))


def _report_model(root: Path) -> dict[str, object]:
    from codetrials.pilot_appliance.reports import build_report
    from codetrials.pilot_appliance.scope import build_scope

    raw_scope = _latest(root, "assessment-scope.yaml")
    scope = build_scope(raw_scope) if isinstance(raw_scope, str) else None
    return build_report(
        scope=scope,
        connection_plan=_latest_dict(root, "connection-plan.json"),
        run=_latest_dict(root, "assessment-run.json"),
        findings=_latest_dict(root, "assessment-findings.json"),
        proof=_latest_dict(root, "assessment-proof.json"))


def _body(
    artifact: str, payload: object, extra: dict[str, object], *, state: str | None = None,
) -> dict[str, object]:
    if state is None:
        state = (
            str(cast("dict[str, object]", payload).get("state", "assessment_ready"))
            if isinstance(payload, dict) else "assessment_ready")
    body: dict[str, object] = {
        "schema_version": ASSESSMENT_API_VERSION,
        "state": state,
        "artifact": artifact,
        "artifact_hash": hash_obj(cast("object", payload)),
        "label": "local_demo",
        "privacy": (
            "source-free Assessment API response; hashes, buckets, categories, reason codes, and "
            "signatures only. No live call, ticket, remediation, or Docker."
        ),
    }
    body.update(extra)
    return body


def _response(payload: Mapping[str, object]) -> JSONResponse:
    if find_forbidden_keys(dict(payload)):
        raise HTTPException(status_code=500, detail="Assessment API response failed privacy check")
    return JSONResponse(dict(payload))
