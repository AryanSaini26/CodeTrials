"""Object models for the AppSec Digital Twin.

These models describe the discovered application *surface* (frameworks, languages, routes,
auth middleware, data models, dependency/CI/IaC surfaces) and the route model. Public
projections carry only categories, hashes, and counts — never raw paths or source.
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass
from typing import cast

SCHEMA_VERSION = "1.0"

FRAMEWORKS: tuple[str, ...] = (
    "fastapi", "flask", "django", "express", "node-http", "nextjs", "openapi",
    "graphql", "unknown",
)
LANGUAGES: tuple[str, ...] = ("python", "typescript", "javascript", "go", "ruby", "unknown")
HTTP_METHODS: tuple[str, ...] = ("GET", "POST", "PUT", "PATCH", "DELETE", "UNKNOWN")
ENDPOINT_CATEGORIES: tuple[str, ...] = (
    "api", "admin", "auth", "user_object", "payment", "unknown",
)


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def surface_id(seed: str) -> str:
    return f"ctsurf_{content_hash(seed)[:12]}"


def route_id(method: str, endpoint: str) -> str:
    return f"route_{content_hash(f'{method}:{endpoint}')[:12]}"


class SurfaceModelError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class RouteModel:
    route_id: str
    method: str
    endpoint_hash: str
    endpoint_category: str
    handler_hash: str
    framework: str
    auth_required: str  # yes | no | unknown
    sensitive: bool

    def validate(self) -> None:
        if self.method not in HTTP_METHODS:
            raise SurfaceModelError(f"invalid method: {self.method!r}")
        if self.endpoint_category not in ENDPOINT_CATEGORIES:
            raise SurfaceModelError(f"invalid endpoint category: {self.endpoint_category!r}")
        if self.framework not in FRAMEWORKS:
            raise SurfaceModelError(f"invalid framework: {self.framework!r}")
        if self.auth_required not in ("yes", "no", "unknown"):
            raise SurfaceModelError(f"invalid auth_required: {self.auth_required!r}")

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["source_public_safe"] = True
        return data


@dataclass(frozen=True, slots=True)
class AppSurface:
    surface_id: str
    repo_ref_hash: str
    frameworks: tuple[str, ...]
    languages: tuple[str, ...]
    routes: tuple[RouteModel, ...]
    openapi_specs: int
    graphql_schemas: int
    auth_middleware: int
    data_models: int
    dependency_surfaces: int
    ci_surfaces: int
    iac_surfaces: int
    created_at: str
    schema_version: str = SCHEMA_VERSION

    def validate(self) -> None:
        for framework in self.frameworks:
            if framework not in FRAMEWORKS:
                raise SurfaceModelError(f"invalid framework: {framework!r}")
        for language in self.languages:
            if language not in LANGUAGES:
                raise SurfaceModelError(f"invalid language: {language!r}")
        for route in self.routes:
            route.validate()

    def to_dict(self) -> dict[str, object]:
        return {
            "surface_id": self.surface_id,
            "schema_version": self.schema_version,
            "repo_ref_hash": self.repo_ref_hash,
            "frameworks": list(self.frameworks),
            "languages": list(self.languages),
            "routes": [r.to_dict() for r in self.routes],
            "openapi_specs": self.openapi_specs,
            "graphql_schemas": self.graphql_schemas,
            "auth_middleware": self.auth_middleware,
            "data_models": self.data_models,
            "dependency_surfaces": self.dependency_surfaces,
            "ci_surfaces": self.ci_surfaces,
            "iac_surfaces": self.iac_surfaces,
            "created_at": self.created_at,
        }

    def to_public_dict(self) -> dict[str, object]:
        data = self.to_dict()
        data["route_count"] = len(self.routes)
        return data


def route_from_dict(item: dict[str, object]) -> RouteModel:
    return RouteModel(
        route_id=str(item["route_id"]), method=str(item["method"]),
        endpoint_hash=str(item["endpoint_hash"]),
        endpoint_category=str(item["endpoint_category"]),
        handler_hash=str(item.get("handler_hash", "")), framework=str(item["framework"]),
        auth_required=str(item.get("auth_required", "unknown")),
        sensitive=bool(item.get("sensitive", False)),
    )


def surface_from_dict(item: dict[str, object]) -> AppSurface:
    routes = tuple(
        route_from_dict(cast("dict[str, object]", r))
        for r in cast("list[object]", item.get("routes", []))
    )
    return AppSurface(
        surface_id=str(item["surface_id"]), repo_ref_hash=str(item["repo_ref_hash"]),
        frameworks=tuple(str(f) for f in cast("list[object]", item.get("frameworks", []))),
        languages=tuple(str(x) for x in cast("list[object]", item.get("languages", []))),
        routes=routes,
        openapi_specs=int(cast("int", item.get("openapi_specs", 0))),
        graphql_schemas=int(cast("int", item.get("graphql_schemas", 0))),
        auth_middleware=int(cast("int", item.get("auth_middleware", 0))),
        data_models=int(cast("int", item.get("data_models", 0))),
        dependency_surfaces=int(cast("int", item.get("dependency_surfaces", 0))),
        ci_surfaces=int(cast("int", item.get("ci_surfaces", 0))),
        iac_surfaces=int(cast("int", item.get("iac_surfaces", 0))),
        created_at=str(item.get("created_at", "")),
        schema_version=str(item.get("schema_version", SCHEMA_VERSION)),
    )
