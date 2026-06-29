"""Application surface discovery.

Scans a repository for frameworks, languages, routes, auth middleware, data models, and
dependency/CI/IaC surfaces, producing a public-safe ``AppSurface``. Detailed route discovery
is delegated to ``routes.py``. Discovery never copies raw source into artifacts.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from codetrials.appsec_twin.model import (
    AppSurface,
    surface_id,
)
from codetrials.appsec_twin.store import repo_ref_hash

_SKIP_DIRS = {".git", ".codetrials", "node_modules", ".venv", "__pycache__", "dist", "build"}
_LANG_EXT = {
    ".py": "python", ".ts": "typescript", ".tsx": "typescript", ".js": "javascript",
    ".jsx": "javascript", ".go": "go", ".rb": "ruby",
}


def _iter_files(repo_root: Path) -> list[Path]:
    files: list[Path] = []
    for path in repo_root.rglob("*"):
        if any(part in _SKIP_DIRS for part in path.parts):
            continue
        if path.is_file():
            files.append(path)
    return files


def _detect_frameworks(files: list[Path]) -> set[str]:
    frameworks: set[str] = set()
    for path in files:
        name = path.name.lower()
        if name in ("openapi.yaml", "openapi.yml", "openapi.json", "swagger.json"):
            frameworks.add("openapi")
        if path.suffix in (".graphql", ".gql") or name == "schema.graphql":
            frameworks.add("graphql")
        if path.suffix not in (".py", ".ts", ".tsx", ".js", ".jsx"):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:  # pragma: no cover - defensive
            continue
        lowered = text.lower()
        if "fastapi" in lowered:
            frameworks.add("fastapi")
        if "from flask" in lowered or "import flask" in lowered:
            frameworks.add("flask")
        if "django" in lowered and "urlpatterns" in lowered:
            frameworks.add("django")
        if "require('express')" in lowered or 'require("express")' in lowered \
                or "from 'express'" in lowered:
            frameworks.add("express")
        if "createserver" in lowered and "http" in lowered:
            frameworks.add("node-http")
        if "pages/api" in path.as_posix().lower() or "app/api" in path.as_posix().lower():
            frameworks.add("nextjs")
    return frameworks


def _detect_languages(files: list[Path]) -> set[str]:
    return {_LANG_EXT[p.suffix] for p in files if p.suffix in _LANG_EXT}


def discover_surface(repo_root: Path) -> AppSurface:
    files = _iter_files(repo_root)
    frameworks = _detect_frameworks(files) or {"unknown"}
    languages = _detect_languages(files) or {"unknown"}
    # Detailed route discovery is wired in by the route-discovery phase.
    try:
        from codetrials.appsec_twin.routes import discover_routes

        routes = tuple(discover_routes(repo_root))
    except ImportError:  # pragma: no cover - routes module always present
        routes = ()

    def has(name_parts: tuple[str, ...]) -> int:
        return sum(1 for p in files if any(part in p.name.lower() for part in name_parts))

    surface = AppSurface(
        surface_id=surface_id(repo_ref_hash(repo_root)),
        repo_ref_hash=repo_ref_hash(repo_root),
        frameworks=tuple(sorted(frameworks)),
        languages=tuple(sorted(languages)),
        routes=routes,
        openapi_specs=has(("openapi", "swagger")),
        graphql_schemas=sum(1 for p in files if p.suffix in (".graphql", ".gql")),
        auth_middleware=sum(1 for p in files if "auth" in p.name.lower()),
        data_models=has(("model", "schema", "entity")),
        dependency_surfaces=has(("requirements", "package.json", "pyproject", "go.mod")),
        ci_surfaces=sum(1 for p in files if ".github/workflows" in p.as_posix().lower()),
        iac_surfaces=has(("terraform", ".tf", "dockerfile", "compose")),
        created_at=datetime.now(UTC).isoformat(),
    )
    surface.validate()
    return surface
