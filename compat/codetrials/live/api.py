# pyright: reportUnusedFunction=false
"""Local source-free Live GitHub + CI Pilot Bridge API (v3.4)."""

from __future__ import annotations

import json
import os
import tempfile
from collections.abc import Mapping
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

from codetrials.change.common import find_forbidden_keys, hash_obj
from codetrials.risk import scan_and_redact

LIVE_API_VERSION = "3.4"


def create_live_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    """Create a standalone local Live Pilot Bridge API."""

    app = FastAPI(title="CodeTrials Live GitHub + CI Pilot Bridge API", version=LIVE_API_VERSION)
    register_live_api(app, repo_root, token=token)
    return app


def register_live_api(app: FastAPI, repo_root: Path, *, token: str | None = None) -> None:
    """Register source-free ``/api/live/v1/*`` endpoints on an existing FastAPI app."""

    from codetrials.live import store

    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_LIVE_API_TOKEN")

    def _check_auth(authorization: str | None) -> None:
        if auth_token is None:
            return
        if authorization != f"Bearer {auth_token}":
            raise HTTPException(status_code=401, detail="invalid or missing token")

    async def _json(request: Request, *, allow_raw: bool = False) -> dict[str, Any]:
        try:
            payload = await request.json()
        except Exception:
            return {}
        if not isinstance(payload, dict):
            raise HTTPException(status_code=400, detail="request body must be a JSON object")
        data = cast("dict[str, Any]", payload)
        if not allow_raw:
            _assert_public_safe(data, source="live-api-request.json", status_code=400)
        return data

    def _response(payload: dict[str, object], *, latest_name: str | None = None) -> JSONResponse:
        _assert_public_safe(payload, source=latest_name or "live-api-response.json")
        if latest_name is not None:
            store.save_latest(root, latest_name, payload)
        return JSONResponse(payload)

    def _artifact_response(
        *,
        state: str,
        artifact: str,
        payload: object,
        extra: dict[str, object] | None = None,
    ) -> dict[str, object]:
        body: dict[str, object] = {
            "schema_version": LIVE_API_VERSION,
            "state": state,
            "artifact": artifact,
            "artifact_hash": hash_obj(payload),
            "label": "pilot_candidate",
            "privacy": (
                "source-free live API response; hashes, categories, buckets, "
                "recommendations, and proof status only"
            ),
        }
        if extra:
            body.update(extra)
        _assert_public_safe(body, source="live-api-artifact-response.json")
        return body

    def _assurance_from_body(body: dict[str, Any]) -> dict[str, object]:
        value = body.get("assurance", body)
        if value is None or value == {}:
            latest = store.load_latest(root, "assurance-run.json")
            value = latest
        if not isinstance(value, dict):
            raise HTTPException(status_code=400, detail="assurance must be a JSON object")
        assurance = cast("dict[str, object]", value)
        _assert_public_safe(assurance, source="assurance-run.json", status_code=400)
        return assurance

    @app.get("/api/live/v1/health")
    async def live_api_health(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.live.health import build_health_report

        report = build_health_report(root)
        return _response(report)

    @app.get("/api/live/v1/readiness")
    async def live_api_readiness(authorization: str | None = Header(default=None)) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.live.health import build_health_report

        health = build_health_report(root)
        blocking = _int_value(health.get("blocking_count", 0))
        readiness: dict[str, object] = {
            "schema_version": LIVE_API_VERSION,
            "state": "live_readiness_ready" if blocking == 0 else "live_readiness_blocked",
            "health_state": health.get("state", "unknown"),
            "blocking_count": blocking,
            "advisory_count": health.get("advisory_count", 0),
            "checks": health.get("checks", []),
            "label": "pilot_candidate",
            "privacy": "source-free readiness response; no payloads, code, logs, or secrets",
        }
        return _response(readiness)

    @app.post("/api/live/v1/webhook/normalize")
    async def live_api_normalize(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.live.events import normalize_envelope

        body = await _json(request, allow_raw=True)
        try:
            normalized = normalize_envelope(body, source="api-live-webhook")
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        store.save_latest(root, "normalized-event.json", normalized)
        response = _artifact_response(
            state=str(normalized["state"]),
            artifact="normalized_event",
            payload=normalized,
            extra={
                "event_category": normalized["event_category"],
                "action_category": normalized["action_category"],
                "normalized_event": normalized,
            },
        )
        return _response(response)

    @app.post("/api/live/v1/assurance/run")
    async def live_api_assurance(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)

        body = await _json(request)
        event = body.get("event", body.get("normalized_event"))
        if event is None:
            event = store.load_latest(root, "normalized-event.json")
        if not isinstance(event, dict):
            raise HTTPException(status_code=400, detail="event must be a normalized JSON object")
        scanner = body.get("scanner", body.get("scanner_evidence"))
        if scanner is not None and not isinstance(scanner, dict):
            raise HTTPException(status_code=400, detail="scanner must be a JSON object")

        try:
            result = _run_assurance_from_payload(
                cast("dict[str, object]", event),
                cast("dict[str, object] | None", scanner),
            )
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error

        store.save_latest(root, "assurance-run.json", result)
        for name, artifact in cast("dict[str, object]", result.get("artifacts", {})).items():
            store.save_latest(root, name, artifact)
        response = _artifact_response(
            state=str(result["state"]),
            artifact="assurance_run",
            payload=result,
            extra={
                "recommendation": result["recommendation"],
                "decision_state": result["decision_state"],
                "confidence_bucket": result["confidence_bucket"],
                "proof_valid": result["proof_valid"],
                "assurance": result,
            },
        )
        return _response(response)

    @app.post("/api/live/v1/checks/preview")
    async def live_api_check_preview(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.live.checks import render_check_preview

        body = await _json(request)
        try:
            preview = render_check_preview(_assurance_from_body(body))
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        store.save_latest(root, "live-check-preview.json", preview)
        response = _artifact_response(
            state=str(preview["state"]),
            artifact="live_check_preview",
            payload=preview,
            extra={"check": preview},
        )
        return _response(response)

    @app.post("/api/live/v1/comments/preview")
    async def live_api_comment_preview(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.live.comments import render_pr_comment

        body = await _json(request)
        try:
            markdown = render_pr_comment(_assurance_from_body(body))
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        store.save_latest(root, "live-pr-comment-preview.md", markdown)
        response = _artifact_response(
            state="pr_comment_preview_ready",
            artifact="live_pr_comment_preview",
            payload=markdown,
            extra={"markdown": markdown},
        )
        return _response(response)

    @app.post("/api/live/v1/ci/workflow/generate")
    async def live_api_ci_workflow(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.live.ci import (
            render_github_actions_workflow,
            validate_github_actions_workflow,
        )

        body = await _json(request)
        mode = str(body.get("mode", "observe-only"))
        try:
            workflow = render_github_actions_workflow(cast("Any", mode))
            validation = validate_github_actions_workflow(workflow)
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        store.save_latest(root, "codetrials-assurance.yml", workflow)
        response = _artifact_response(
            state=str(validation["state"]),
            artifact="github_actions_workflow",
            payload=workflow,
            extra={"mode": validation["mode"], "workflow": workflow, "validation": validation},
        )
        return _response(response)

    def _run_assurance_from_payload(
        event: dict[str, object],
        scanner: dict[str, object] | None,
    ) -> dict[str, object]:
        from codetrials.live.assurance import run_assurance

        _assert_public_safe(event, source="normalized-event.json", status_code=400)
        if scanner is not None:
            _assert_public_safe(scanner, source="scanner-evidence.json", status_code=400)
        with tempfile.TemporaryDirectory(prefix="codetrials-live-api-") as tmp:
            tmpdir = Path(tmp)
            event_path = tmpdir / "normalized-event.json"
            event_path.write_text(json.dumps(event, sort_keys=True), encoding="utf-8")
            scanner_path: Path | None = None
            if scanner is not None:
                scanner_path = tmpdir / "scanner-evidence.json"
                scanner_path.write_text(json.dumps(scanner, sort_keys=True), encoding="utf-8")
            result = run_assurance(event_path=event_path, scanner_path=scanner_path)
        _assert_public_safe(result, source="assurance-run.json")
        return result


def _assert_public_safe(
    payload: Mapping[str, object],
    *,
    source: str,
    status_code: int = 500,
) -> None:
    forbidden = find_forbidden_keys(dict(payload))
    if forbidden:
        detail = (
            "live API payload contains forbidden private fields: "
            f"{', '.join(sorted(set(forbidden)))}"
        )
        raise HTTPException(
            status_code=status_code,
            detail=detail,
        )
    text = json.dumps(payload, sort_keys=True)
    if scan_and_redact(text, source).matches:
        raise HTTPException(
            status_code=status_code,
            detail="live API payload contains secret-like values",
        )


def _int_value(value: object) -> int:
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return 0
