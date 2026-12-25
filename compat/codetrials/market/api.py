# pyright: reportUnusedFunction=false, reportUnknownArgumentType=false
# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
"""Local source-free Public Launch Surface API."""

from __future__ import annotations

import os
import re
from hashlib import sha256
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError

PRIVATE_KEY_NAMES = {
    "api_key",
    "apikey",
    "authorization",
    "company",
    "company_name",
    "customer",
    "customer_name",
    "email",
    "password",
    "repo",
    "repo_name",
    "repository",
    "secret",
    "token",
    "url",
    "username",
}
PRIVATE_TEXT_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("email", re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)),
    ("url", re.compile(r"\b(?:https?://|www\.)\S+", re.IGNORECASE)),
    ("secret_assignment", re.compile(r"\b(?:api[_-]?key|token|secret)\s*[:=]\s*\S+", re.I)),
    ("aws_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
)


def create_market_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    """Create a standalone Public Launch Surface API."""

    app = FastAPI(title="CodeTrials Public Launch Surface API")
    register_market_api(app, repo_root, token=token)
    return app


def register_market_api(app: FastAPI, repo_root: Path, *, token: str | None = None) -> None:
    """Register v1 Public Launch Surface JSON API endpoints on an existing app."""

    from codetrials.market.runtime_store import init_market_layout

    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_MARKET_API_TOKEN")

    def _check_auth(authorization: str | None) -> None:
        if auth_token is None:
            return
        if authorization != f"Bearer {auth_token}":
            raise HTTPException(status_code=401, detail="invalid or missing token")

    def _latest() -> Path:
        return init_market_layout(root)

    def _rel(path: Path) -> str:
        try:
            return str(path.resolve().relative_to(root))
        except ValueError:
            return path.name

    def _artifact_response(
        *,
        state: str,
        artifact: str,
        path: Path,
        extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "schema_version": "3.1",
            "state": state,
            "artifact": artifact,
            "path": _rel(path),
            "label": "local_demo",
            "privacy": (
                "source-free API response; artifact bodies and private buyer data are omitted"
            ),
        }
        if path.is_file():
            content = path.read_bytes()
            payload["sha256"] = sha256(content).hexdigest()
            payload["size_bytes"] = len(content)
        if extra:
            payload.update(extra)
        return _assert_public_safe(payload)

    async def _json(request: Request) -> dict[str, Any]:
        try:
            payload = await request.json()
        except Exception:
            return {}
        if not isinstance(payload, dict):
            raise HTTPException(status_code=400, detail="request body must be a JSON object")
        data = cast("dict[str, Any]", payload)
        issues = _private_issues(data)
        if issues:
            raise HTTPException(
                status_code=400,
                detail=f"request contains forbidden private content: {', '.join(issues)}",
            )
        return data

    def _safe_repo_path(value: object, default: str) -> Path:
        relative = Path(str(value or default))
        if relative.is_absolute() or ".." in relative.parts:
            raise HTTPException(status_code=400, detail="path must stay inside repository")
        candidate = (root / relative).resolve()
        try:
            candidate.relative_to(root)
        except ValueError as error:
            raise HTTPException(
                status_code=400,
                detail="path must stay inside repository",
            ) from error
        return candidate

    @app.post("/api/market/v1/positioning")
    async def market_api_positioning(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.market.positioning import generate_positioning, write_positioning_json

        body = await _json(request)
        offer = str(body.get("offer", "ai-coding-agent-security-assessment"))
        out = _latest() / "positioning.json"
        try:
            positioning = generate_positioning(offer)
            write_positioning_json(out, offer=offer)
        except (OSError, ValueError, ValidationError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return JSONResponse(
            _artifact_response(
                state="positioning_ready",
                artifact="positioning",
                path=out,
                extra={"offer": offer, "positioning": positioning.model_dump(mode="json")},
            )
        )

    @app.post("/api/market/v1/landing-page")
    async def market_api_landing_page(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.market.landing_page import write_landing_page

        body = await _json(request)
        profile = str(body.get("profile", "security-platform"))
        latest = _latest()
        markdown = latest / "landing-page.md"
        html = latest / "landing-page.html"
        try:
            write_landing_page(markdown, format_name="markdown", profile=profile)
            write_landing_page(html, format_name="html", profile=profile)
        except (OSError, ValueError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return JSONResponse(
            _artifact_response(
                state="landing_page_ready",
                artifact="landing_page",
                path=html,
                extra={"profile": profile, "markdown_path": _rel(markdown)},
            )
        )

    @app.post("/api/market/v1/demo-site")
    async def market_api_demo_site(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.market.demo_site import generate_demo_site

        body = await _json(request)
        scenario = str(body.get("scenario", "ai-coding-agent-security-assessment"))
        out = root / "site" / "demo"
        try:
            generate_demo_site(out, scenario=scenario)
        except (OSError, ValueError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return JSONResponse(
            _artifact_response(
                state="demo_site_ready",
                artifact="demo_site",
                path=out / "index.html",
                extra={"scenario": scenario, "directory": _rel(out)},
            )
        )

    @app.post("/api/market/v1/report-gallery")
    async def market_api_report_gallery(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.market.report_gallery import generate_report_gallery

        body = await _json(request)
        source = _safe_repo_path(body.get("source"), ".codetrials")
        out = root / "site" / "reports"
        try:
            gallery = generate_report_gallery(source, out)
        except OSError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return JSONResponse(
            _artifact_response(
                state="report_gallery_ready",
                artifact="report_gallery",
                path=out / "index.html",
                extra={
                    "directory": _rel(out),
                    "sample_count": len(gallery.samples),
                    "warning_count": len(gallery.warnings),
                },
            )
        )

    @app.post("/api/market/v1/demo-request/schema")
    async def market_api_demo_request_schema(
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.market.demo_request import write_demo_request_schema

        out = _latest() / "demo-request-schema.json"
        try:
            write_demo_request_schema(out)
        except OSError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return JSONResponse(
            _artifact_response(
                state="demo_request_schema_ready",
                artifact="demo_request_schema",
                path=out,
            )
        )

    @app.post("/api/market/v1/pipeline")
    async def market_api_pipeline_post(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.market.pipeline import add_lead, load_pipeline, move_lead, write_pipeline

        body = await _json(request)
        out = _latest() / "pipeline.json"
        try:
            lead_id = body.get("lead_id")
            if lead_id:
                moved = move_lead(out, str(lead_id), stage=str(body.get("stage", "discovery")))
                pipeline = load_pipeline(out)
                return JSONResponse(
                    _artifact_response(
                        state="pipeline_lead_moved",
                        artifact="pipeline",
                        path=out,
                        extra={
                            "lead": moved.model_dump(mode="json"),
                            "lead_count": len(pipeline.leads),
                        },
                    )
                )
            if bool(body.get("reset", True)):
                write_pipeline(out)
            else:
                try:
                    load_pipeline(out)
                except ValueError:
                    write_pipeline(out)
            if body.get("add_sample_lead", True):
                add_lead(
                    out,
                    persona=str(body.get("persona", "appsec")),
                    stage=str(body.get("stage", "discovery")),
                    source=str(body.get("source", "warm_intro")),
                    qualification_bucket=str(body.get("qualification", "high")),
                    last_touch_bucket=str(body.get("last_touch", "this_week")),
                )
            pipeline = load_pipeline(out)
        except (OSError, ValueError, ValidationError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return JSONResponse(
            _artifact_response(
                state="pipeline_ready",
                artifact="pipeline",
                path=out,
                extra={"lead_count": len(pipeline.leads)},
            )
        )

    @app.get("/api/market/v1/pipeline")
    async def market_api_pipeline_get(
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.market.pipeline import load_pipeline

        out = _latest() / "pipeline.json"
        try:
            pipeline = load_pipeline(out)
        except ValueError as error:
            raise HTTPException(status_code=404, detail=str(error)) from error
        return JSONResponse(
            _artifact_response(
                state="pipeline_ready",
                artifact="pipeline",
                path=out,
                extra={
                    "pipeline": pipeline.model_dump(mode="json"),
                    "lead_count": len(pipeline.leads),
                },
            )
        )

    @app.post("/api/market/v1/sales-call/plan")
    async def market_api_sales_call_plan(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.market.sales_call import write_call_plan, write_notes_template

        body = await _json(request)
        persona = str(body.get("persona", "appsec"))
        latest = _latest()
        plan = latest / "discovery-call-plan.md"
        notes = latest / "call-notes-template.md"
        try:
            write_call_plan(plan, persona=persona)
            write_notes_template(notes, persona=persona)
        except (OSError, ValueError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return JSONResponse(
            _artifact_response(
                state="sales_call_plan_ready",
                artifact="sales_call_plan",
                path=plan,
                extra={"persona": persona, "notes_template_path": _rel(notes)},
            )
        )

    @app.post("/api/market/v1/pilot-conversion/plan")
    async def market_api_pilot_conversion_plan(
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.market.pilot_conversion import write_pilot_conversion_plan

        out = _latest() / "pilot-conversion-plan.md"
        try:
            write_pilot_conversion_plan(out)
        except (OSError, ValueError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return JSONResponse(
            _artifact_response(
                state="pilot_conversion_plan_ready",
                artifact="pilot_conversion_plan",
                path=out,
            )
        )

    @app.post("/api/market/v1/validate-public-assets")
    async def market_api_validate_public_assets(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.market.public_assets import write_public_asset_validation

        body = await _json(request)
        source = _safe_repo_path(body.get("path"), "site")
        out = _latest() / "public-asset-validation.json"
        try:
            report = write_public_asset_validation(source, out)
        except (OSError, ValueError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return JSONResponse(
            _artifact_response(
                state=report.state,
                artifact="public_asset_validation",
                path=out,
                extra={
                    "checked_files": len(report.checked_files),
                    "issue_count": len(report.issues),
                },
            )
        )

    @app.get("/api/market/v1/readiness")
    async def market_api_readiness() -> JSONResponse:
        from codetrials.market.report import build_market_report

        latest = _latest()
        report = build_market_report(latest)
        return JSONResponse(
            _assert_public_safe(
                {
                    "schema_version": "3.1",
                    "state": report.readiness,
                    "artifact": "readiness",
                    "path": _rel(latest),
                    "label": "local_demo",
                    "present_sections": report.present_sections,
                    "total_sections": report.total_sections,
                    "sections": [
                        {
                            "category": section.key,
                            "status": section.status,
                            "artifact_count": section.artifact_count,
                            "expected_artifacts": section.expected_artifacts,
                        }
                        for section in report.sections
                    ],
                    "privacy": (
                        "source-free readiness response; artifact bodies and private data omitted"
                    ),
                }
            )
        )


def _private_issues(value: object, *, path: str = "$") -> list[str]:
    issues: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            key_text = str(key)
            if key_text.lower() in PRIVATE_KEY_NAMES:
                issues.append(f"{path}.{key_text}: forbidden key")
            issues.extend(_private_issues(item, path=f"{path}.{key_text}"))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            issues.extend(_private_issues(item, path=f"{path}[{index}]"))
    elif isinstance(value, str):
        for name, pattern in PRIVATE_TEXT_PATTERNS:
            if pattern.search(value):
                issues.append(f"{path}: {name}")
    return issues


def _redact(value: object) -> object:
    if isinstance(value, dict):
        redacted: dict[str, object] = {}
        for key, item in value.items():
            key_text = str(key)
            redacted[key_text] = (
                "[REDACTED]" if key_text.lower() in PRIVATE_KEY_NAMES else _redact(item)
            )
        return redacted
    if isinstance(value, list):
        return [_redact(item) for item in value]
    if isinstance(value, str):
        text = value
        for _, pattern in PRIVATE_TEXT_PATTERNS:
            text = pattern.sub("[REDACTED]", text)
        return text
    return value


def _assert_public_safe(payload: dict[str, Any]) -> dict[str, Any]:
    safe = cast("dict[str, Any]", _redact(payload))
    issues = _private_issues(safe)
    if issues:
        raise HTTPException(
            status_code=500,
            detail=f"market API generated forbidden private content: {', '.join(issues)}",
        )
    return safe
