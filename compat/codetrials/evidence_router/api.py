# pyright: reportUnusedFunction=false
"""Local source-free Evidence Router API (Phase 21).

Exposes ``/api/evidence-router/v1/*`` endpoints that normalize findings, link evidence, decide
routing, generate OCSF/ECS events and destination previews, verify export proofs, and report health.
Every response passes the forbidden-key guard before serialization. No endpoint sends a real event,
opens a real ticket, makes a live external call, or remediates. Responses carry hashes, buckets,
categories, reason codes, and signatures only.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from fastapi import Body, FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse

from codetrials.evidence_router import store
from codetrials.evidence_router.common import find_forbidden_keys, hash_obj
from codetrials.evidence_router.evidence import link_evidence
from codetrials.evidence_router.export_proof import explain_export_proof, verify_export_proof
from codetrials.evidence_router.finding import normalize_finding
from codetrials.evidence_router.health import build_health
from codetrials.evidence_router.normalize import to_ecs, to_ocsf
from codetrials.evidence_router.previews import (
    preview_datadog,
    preview_github_issue,
    preview_jira,
    preview_linear,
    preview_pagerduty,
    preview_slack,
    preview_splunk,
)
from codetrials.evidence_router.reports import build_bundle, build_report
from codetrials.evidence_router.routing import decide_route

EVIDENCE_ROUTER_API_VERSION = "1.0"


def create_evidence_router_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    """Create a standalone local Evidence Router API."""
    app = FastAPI(title="CodeTrials Evidence Router API", version=EVIDENCE_ROUTER_API_VERSION)
    register_evidence_router_api(app, repo_root, token=token)
    return app


def _load(root: Path, name: str) -> dict[str, object] | None:
    payload = store.load_latest(root, name)
    return cast("dict[str, object]", payload) if isinstance(payload, dict) else None


def _latest_finding(root: Path) -> dict[str, object]:
    return _load(root, "normalized-finding.json") or _load(root, "finding.json") or {}


def register_evidence_router_api(
    app: FastAPI, repo_root: Path, *, token: str | None = None,
) -> None:
    """Register source-free ``/api/evidence-router/v1/*`` endpoints."""
    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get(
        "CODETRIALS_EVIDENCE_ROUTER_API_TOKEN")

    def _check_auth(authorization: str | None) -> None:
        if auth_token is None:
            return
        if authorization != f"Bearer {auth_token}":
            raise HTTPException(status_code=401, detail="invalid or missing token")

    def _body_dict(body: object) -> dict[str, object]:
        return cast("dict[str, object]", body) if isinstance(body, dict) else {}

    @app.post("/api/evidence-router/v1/finding/normalize")
    async def er_api_finding(
        body: object = Body(default=None),
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        raw = _body_dict(body) or _latest_finding(root)
        finding = normalize_finding(raw)
        store.save_latest(root, "normalized-finding.json", finding)
        return _response(_body("evidence_router_finding", finding, {"finding": finding}))

    @app.post("/api/evidence-router/v1/evidence/link")
    async def er_api_evidence(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        evidence = link_evidence(root, _latest_finding(root))
        store.save_latest(root, "routing-evidence.json", evidence)
        return _response(_body("evidence_router_evidence", evidence, {"evidence": evidence}))

    @app.post("/api/evidence-router/v1/route/decide")
    async def er_api_route(
        body: object = Body(default=None),
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        profile = str(_body_dict(body).get("profile", "slack-security"))
        decision = decide_route(
            _latest_finding(root), profile, evidence=_load(root, "routing-evidence.json"))
        store.save_latest(root, "routing-decision.json", decision)
        return _response(_body("evidence_router_decision", decision, {"decision": decision}))

    @app.post("/api/evidence-router/v1/normalize/ocsf")
    async def er_api_ocsf(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        event = to_ocsf(_latest_finding(root))
        store.save_latest(root, "ocsf-event.json", event)
        return _response(_body("evidence_router_ocsf", event, {"event": event}))

    @app.post("/api/evidence-router/v1/normalize/ecs")
    async def er_api_ecs(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        event = to_ecs(_latest_finding(root))
        store.save_latest(root, "ecs-event.json", event)
        return _response(_body("evidence_router_ecs", event, {"event": event}))

    @app.post("/api/evidence-router/v1/preview/slack")
    async def er_api_slack(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        preview = preview_slack(_latest_finding(root))
        store.save_latest(root, "slack-alert-preview.json", preview)
        return _response(_body("evidence_router_slack", preview, {"preview": preview}))

    @app.post("/api/evidence-router/v1/preview/jira")
    async def er_api_jira(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        preview = preview_jira(_latest_finding(root))
        store.save_latest(root, "jira-ticket-preview.json", preview)
        return _response(_body("evidence_router_jira", preview, {"preview": preview}))

    @app.post("/api/evidence-router/v1/preview/linear")
    async def er_api_linear(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        preview = preview_linear(_latest_finding(root))
        store.save_latest(root, "linear-ticket-preview.json", preview)
        return _response(_body("evidence_router_linear", preview, {"preview": preview}))

    @app.post("/api/evidence-router/v1/preview/github")
    async def er_api_github(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        preview = preview_github_issue(_latest_finding(root))
        store.save_latest(root, "github-issue-preview.json", preview)
        return _response(_body("evidence_router_github", preview, {"preview": preview}))

    @app.post("/api/evidence-router/v1/preview/pagerduty")
    async def er_api_pagerduty(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        preview = preview_pagerduty(_latest_finding(root))
        store.save_latest(root, "pagerduty-event-preview.json", preview)
        return _response(_body("evidence_router_pagerduty", preview, {"preview": preview}))

    @app.post("/api/evidence-router/v1/preview/siem")
    async def er_api_siem(
        body: object = Body(default=None),
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        kind = str(_body_dict(body).get("kind", "splunk"))
        finding = _latest_finding(root)
        preview = preview_datadog(finding) if kind == "datadog" else preview_splunk(finding)
        name = "datadog-event-preview.json" if kind == "datadog" else "splunk-hec-preview.json"
        store.save_latest(root, name, preview)
        return _response(_body("evidence_router_siem", preview, {"preview": preview}))

    @app.post("/api/evidence-router/v1/export-proof/verify")
    async def er_api_proof(
        body: object = Body(default=None),
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        proof = _body_dict(body) or _load(root, "export-proof.json") or {}
        verified = verify_export_proof(proof)
        explanation = explain_export_proof(proof)
        state = "route_proof_valid" if verified else "route_proof_invalid"
        return _response(_body(
            "evidence_router_proof_verification", explanation,
            {"verification": explanation, "verified": verified}, state=state))

    @app.get("/api/evidence-router/v1/health")
    async def er_api_health(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        raw_config = store.load_latest(root, "evidence-router-config.yaml")
        report = build_health(
            config_text=raw_config if isinstance(raw_config, str) else None,
            finding=_load(root, "normalized-finding.json"),
            evidence=_load(root, "routing-evidence.json"),
            preview=_load(root, "slack-alert-preview.json"),
            export_proof=_load(root, "export-proof.json"))
        return _response(_body("evidence_router_health", report, {"health": report}))

    @app.get("/api/evidence-router/v1/report")
    async def er_api_report(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        bundle = build_bundle(
            finding=_load(root, "normalized-finding.json"),
            evidence=_load(root, "routing-evidence.json"),
            decision=_load(root, "routing-decision.json"),
            ocsf_event=_load(root, "ocsf-event.json"),
            ecs_event=_load(root, "ecs-event.json"),
            export_proof=_load(root, "export-proof.json"))
        report = build_report(bundle)
        return _response(_body("evidence_router_report", report, {"report": report}))

    @app.get("/api/evidence-router/v1/readiness")
    async def er_api_readiness(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        doctor = store.doctor(root)
        return _response(_body("evidence_router_readiness", doctor, {
            "readiness": doctor, "initialized": doctor.get("initialized", False)}))


def _body(
    artifact: str, payload: object, extra: dict[str, object], *, state: str | None = None,
) -> dict[str, object]:
    if state is None:
        state = (
            str(cast("dict[str, object]", payload).get("state", "route_ready"))
            if isinstance(payload, dict) else "route_ready")
    body: dict[str, object] = {
        "schema_version": EVIDENCE_ROUTER_API_VERSION,
        "state": state,
        "artifact": artifact,
        "artifact_hash": hash_obj(cast("object", payload)),
        "label": "local_demo",
        "privacy": (
            "source-free Evidence Router API response; hashes, buckets, categories, reason codes, "
            "and signatures only. No live send, ticket, event, or remediation."
        ),
    }
    body.update(extra)
    return body


def _response(payload: Mapping[str, object]) -> JSONResponse:
    if find_forbidden_keys(dict(payload)):
        raise HTTPException(
            status_code=500, detail="Evidence Router API response failed privacy check")
    return JSONResponse(dict(payload))
