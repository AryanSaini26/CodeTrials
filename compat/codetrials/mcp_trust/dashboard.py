# pyright: reportUnusedFunction=false
"""Local dashboard routes for MCP Trust Fabric artifacts."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TypeVar
from urllib.parse import quote

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.templating import Jinja2Templates

from codetrials.mcp_trust import store
from codetrials.mcp_trust.privacy import assert_mcp_public_artifact
from codetrials.mcp_trust.report import build_report_model

_TEMPLATES = Jinja2Templates(directory=Path(__file__).parents[1] / "dashboard" / "templates")
_F = TypeVar("_F", bound=Callable[..., object])

_SECTION_ARTIFACTS: dict[str, tuple[str, ...]] = {
    "inventory": (
        "mcp-local-discovery.json",
        "mcp-inventory.json",
        "normalized-mcp-inventory.json",
    ),
    "auth": ("mcp-auth-posture.json", "mcp-oauth-posture.json"),
    "risk": (
        "tool-descriptor-risk.json",
        "tool-drift-risk.json",
        "tool-permission-risk.json",
    ),
    "attestation": ("capability-attestation.json",),
    "policy": ("mcp-trust-policy.yaml", "mcp-policy-decision.json"),
    "bom": ("mcp-bom.json",),
    "evidence": ("mcp-trust-evidence-bundle.json", "mcp-trust-proof.json"),
    "reports": (
        "mcp-trust-report.html",
        "mcp-trust-report.md",
        "mcp-trust-pr-comment.md",
        "mcp-trust-check.json",
    ),
    "feeds": (
        "gateway-mcp-feed.json",
        "change-mcp-feed.json",
        "trust-mcp-feed.json",
        "live-mcp-feed.json",
        "adr-mcp-feed.json",
    ),
}


@dataclass(frozen=True, slots=True)
class McpTrustDashboardArtifact:
    name: str
    present: bool
    href: str
    preview: str


@dataclass(frozen=True, slots=True)
class McpTrustDashboardSection:
    key: str
    label: str
    artifacts: tuple[McpTrustDashboardArtifact, ...]

    @property
    def present_count(self) -> int:
        return sum(1 for artifact in self.artifacts if artifact.present)


def register_mcp_trust_dashboard(app: FastAPI, repo_root: Path) -> None:
    """Register source-free MCP Trust dashboard pages."""

    root = repo_root.resolve()

    def _both(path: str) -> Callable[[_F], _F]:
        def decorator(func: _F) -> _F:
            app.get(f"/app{path}", response_class=HTMLResponse)(func)
            app.get(path, response_class=HTMLResponse)(func)
            return func

        return decorator

    @_both("/mcp-trust")
    def mcp_trust_index(request: Request) -> HTMLResponse:
        status = store.status_summary(root)
        report = build_report_model(root)
        sections = _sections(root)
        return _TEMPLATES.TemplateResponse(
            request=request,
            name="mcp_trust.html",
            context={
                "status": status,
                "report": report,
                "sections": sections,
                "latest_dir": str(store.latest_dir(root)),
            },
        )

    @_both("/mcp-trust/{section}")
    def mcp_trust_section(request: Request, section: str) -> HTMLResponse:
        if section not in _SECTION_ARTIFACTS:
            raise HTTPException(status_code=404, detail="MCP Trust section not found")
        selected = _section(root, section)
        return _TEMPLATES.TemplateResponse(
            request=request,
            name="mcp_trust_section.html",
            context={"section": selected},
        )

    @app.get("/mcp-trust/artifacts/{artifact_name}")
    @app.get("/app/mcp-trust/artifacts/{artifact_name}")
    def mcp_trust_artifact(artifact_name: str) -> FileResponse:
        if artifact_name not in store.LATEST_FILES:
            raise HTTPException(status_code=404, detail="MCP Trust artifact not found")
        latest = store.latest_dir(root).resolve()
        candidate = (latest / artifact_name).resolve()
        if not candidate.is_relative_to(latest) or not candidate.is_file():
            raise HTTPException(status_code=404, detail="MCP Trust artifact not found")
        payload = store.load_latest(root, artifact_name)
        if payload is not None:
            assert_mcp_public_artifact(payload, source=artifact_name)
        return FileResponse(candidate)


def _sections(repo_root: Path) -> tuple[McpTrustDashboardSection, ...]:
    return tuple(_section(repo_root, key) for key in _SECTION_ARTIFACTS)


def _section(repo_root: Path, key: str) -> McpTrustDashboardSection:
    return McpTrustDashboardSection(
        key=key,
        label=key.replace("-", " ").replace("_", " ").title(),
        artifacts=tuple(_artifact(repo_root, name) for name in _SECTION_ARTIFACTS[key]),
    )


def _artifact(repo_root: Path, name: str) -> McpTrustDashboardArtifact:
    payload = store.load_latest(repo_root, name)
    present = payload is not None
    return McpTrustDashboardArtifact(
        name=name,
        present=present,
        href=f"/mcp-trust/artifacts/{quote(name)}",
        preview=_preview(payload) if present else "Not generated yet.",
    )


def _preview(payload: object) -> str:
    assert_mcp_public_artifact(payload, source="mcp-trust-dashboard-preview")
    if isinstance(payload, (dict, list)):
        return json.dumps(payload, indent=2, sort_keys=True)
    return str(payload)
