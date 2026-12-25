# pyright: reportUnusedFunction=false, reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false, reportUnknownVariableType=false
"""Local source-free Launch Kit API."""

from __future__ import annotations

import json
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


def create_launch_api(repo_root: Path, *, token: str | None = None) -> FastAPI:
    """Create a standalone Launch Kit API."""

    app = FastAPI(title="CodeTrials Launch Kit API")
    register_launch_api(app, repo_root, token=token)
    return app


def register_launch_api(app: FastAPI, repo_root: Path, *, token: str | None = None) -> None:
    """Register v1 Launch Kit JSON API endpoints on an existing app."""

    from codetrials.launch.runtime_store import init_launch_layout

    root = repo_root.resolve()
    auth_token = token if token is not None else os.environ.get("CODETRIALS_LAUNCH_API_TOKEN")

    def _check_auth(authorization: str | None) -> None:
        if auth_token is None:
            return
        if authorization != f"Bearer {auth_token}":
            raise HTTPException(status_code=401, detail="invalid or missing token")

    def _latest() -> Path:
        return init_launch_layout(root)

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
            "schema_version": "3.0",
            "state": state,
            "artifact": artifact,
            "path": _rel(path),
            "label": "local_demo",
            "privacy": (
                "source-free API response; raw source, prompts, logs, diffs, repo names, URLs, "
                "emails, secrets, and private buyer data are omitted"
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

    @app.post("/api/launch/v1/intake")
    async def launch_api_intake(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.launch.intake import create_intake, write_intake

        body = await _json(request)
        profile = str(body.get("profile", "appsec"))
        out = _latest() / "intake.json"
        try:
            intake = create_intake(profile)
            write_intake(out, intake)
        except (OSError, ValueError, ValidationError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return JSONResponse(
            _artifact_response(
                state="intake_created",
                artifact="intake",
                path=out,
                extra={"intake": intake.model_dump(mode="json")},
            )
        )

    @app.post("/api/launch/v1/intake/score")
    async def launch_api_intake_score(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.launch.intake import LaunchIntake, create_intake, load_intake
        from codetrials.launch.qualification import score_intake, write_qualification_score

        body = await _json(request)
        try:
            if isinstance(body.get("intake"), dict):
                intake = LaunchIntake.model_validate(body["intake"])
            else:
                try:
                    intake = load_intake(_latest() / "intake.json")
                except ValueError:
                    intake = create_intake(str(body.get("profile", "appsec")))
            score = score_intake(intake)
            out = _latest() / "qualification-score.json"
            write_qualification_score(out, score)
        except (OSError, ValueError, ValidationError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return JSONResponse(
            _artifact_response(
                state=f"lead_{score.outcome}",
                artifact="qualification_score",
                path=out,
                extra={"score": score.model_dump(mode="json")},
            )
        )

    @app.post("/api/launch/v1/scope")
    async def launch_api_scope(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.launch.scope import write_scope

        body = await _json(request)
        out = _latest() / "pilot-scope.md"
        try:
            write_scope(out, str(body.get("profile", "github-mcp-ci")))
        except (OSError, ValueError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return JSONResponse(
            _artifact_response(state="pilot_scope_ready", artifact="scope", path=out)
        )

    @app.post("/api/launch/v1/map")
    async def launch_api_map(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.launch.mutual_action_plan import write_map

        body = await _json(request)
        latest = _latest()
        out = latest / "mutual-action-plan.md"
        scope_path = latest / "pilot-scope.md"
        try:
            write_map(
                out,
                profile=str(body.get("profile", "14-day")),
                scope_path=scope_path if scope_path.is_file() else None,
            )
        except (OSError, ValueError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return JSONResponse(
            _artifact_response(state="mutual_action_plan_ready", artifact="map", path=out)
        )

    @app.post("/api/launch/v1/success-criteria")
    async def launch_api_success_criteria(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.launch.success_criteria import (
            generate_success_criteria,
            write_success_criteria,
        )

        body = await _json(request)
        profile = str(body.get("profile", "github-mcp-ci"))
        out = _latest() / "success-criteria.json"
        try:
            document = generate_success_criteria(profile)
            write_success_criteria(out, profile)
        except (OSError, ValueError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return JSONResponse(
            _artifact_response(
                state="success_criteria_ready",
                artifact="success_criteria",
                path=out,
                extra={"success_criteria": document.to_dict()},
            )
        )

    @app.post("/api/launch/v1/assessment")
    async def launch_api_assessment(
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.launch.assessment import build_assessment_package, write_executive_summary

        latest = _latest()
        out = latest / "assessment"
        try:
            package = build_assessment_package(root / ".codetrials", out)
            summary_path = write_executive_summary(out, out / "executive-summary.md")
        except (OSError, ValueError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return JSONResponse(
            _artifact_response(
                state="assessment_package_ready",
                artifact="assessment",
                path=out / "manifest.json",
                extra={
                    "section_count": len(package.sections),
                    "warning_count": len(package.warnings),
                    "executive_summary_path": _rel(summary_path),
                },
            )
        )

    @app.post("/api/launch/v1/proposal")
    async def launch_api_proposal(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.launch.proposal import write_proposal

        body = await _json(request)
        tier = str(body.get("tier", "design-partner"))
        filename = "paid-assessment-proposal.md" if tier == "paid-assessment" else "proposal.md"
        out = _latest() / filename
        try:
            write_proposal(out, tier)
        except (OSError, ValueError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return JSONResponse(
            _artifact_response(
                state="proposal_ready",
                artifact="proposal",
                path=out,
                extra={"tier": tier},
            )
        )

    @app.post("/api/launch/v1/outreach/email")
    async def launch_api_outreach_email(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.launch.outreach import generate_email, write_email

        body = await _json(request)
        persona = str(body.get("persona", "appsec"))
        out = _latest() / "outreach" / f"{persona}-email.md"
        try:
            email = generate_email(persona)
            write_email(out, persona)
        except (OSError, ValueError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return JSONResponse(
            _artifact_response(
                state="outreach_ready",
                artifact="outreach_email",
                path=out,
                extra={"persona": email.persona_id, "subject": email.subject},
            )
        )

    @app.post("/api/launch/v1/outreach/linkedin")
    async def launch_api_outreach_linkedin(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.launch.outreach import generate_linkedin, write_linkedin

        body = await _json(request)
        persona = str(body.get("persona", "appsec"))
        out = _latest() / "outreach" / f"{persona}-linkedin.md"
        try:
            message = generate_linkedin(persona)
            write_linkedin(out, persona)
        except (OSError, ValueError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return JSONResponse(
            _artifact_response(
                state="outreach_ready",
                artifact="outreach_linkedin",
                path=out,
                extra={"persona": message.key, "kind": message.kind},
            )
        )

    @app.post("/api/launch/v1/pilot-summary")
    async def launch_api_pilot_summary(
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.launch.pilot_summary import generate_pilot_summary, write_pilot_summary

        latest = _latest()
        source = latest / "assessment"
        out = latest / "pilot-summary.md"
        try:
            summary = generate_pilot_summary(source)
            write_pilot_summary(source, out)
        except (OSError, ValueError, json.JSONDecodeError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return JSONResponse(
            _artifact_response(
                state="pilot_summary_ready",
                artifact="pilot_summary",
                path=out,
                extra={
                    "strength": summary.strength,
                    "present_count": summary.present_count,
                    "total_sections": summary.total_sections,
                    "warning_count": summary.warning_count,
                },
            )
        )

    @app.post("/api/launch/v1/case-study")
    async def launch_api_case_study(
        request: Request, authorization: str | None = Header(default=None)
    ) -> JSONResponse:
        _check_auth(authorization)
        from codetrials.launch.case_study import generate_case_study_draft, write_case_study_draft

        body = await _json(request)
        latest = _latest()
        source = latest / "pilot-summary.md"
        out = latest / "case-study-draft.md"
        label = str(body.get("label", "local_demo"))
        try:
            draft = generate_case_study_draft(source, label)
            write_case_study_draft(source, out, label)
        except (OSError, ValueError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return JSONResponse(
            _artifact_response(
                state="case_study_draft_ready",
                artifact="case_study",
                path=out,
                extra={
                    "label": draft.label,
                    "source_available": draft.source_available,
                    "evidence_strength": draft.evidence_strength,
                },
            )
        )

    @app.get("/api/launch/v1/readiness")
    async def launch_api_readiness() -> JSONResponse:
        from codetrials.launch.report import build_launch_report

        latest = _latest()
        report = build_launch_report(latest)
        return JSONResponse(
            _assert_public_safe({
                "schema_version": "3.0",
                "state": report.readiness,
                "artifact": "readiness",
                "path": _rel(latest),
                "label": "local_demo",
                "present_count": report.present_count,
                "total_count": report.total_count,
                "statuses": [
                    {"category": category, "status": status}
                    for category, status in report.statuses
                ],
                "privacy": (
                    "source-free readiness response; artifact contents and private data omitted"
                ),
            })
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
            detail=f"launch API generated forbidden private content: {', '.join(issues)}",
        )
    return safe
