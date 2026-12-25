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


AUTH_MECHANISMS: tuple[str, ...] = ("jwt", "session_cookie", "api_key", "oauth", "unknown")
ROLES: tuple[str, ...] = ("anonymous", "user", "admin", "service_account")


@dataclass(frozen=True, slots=True)
class RouteAuth:
    route_id: str
    required_role: str  # user | admin | anonymous | unknown
    ownership_check: str  # present | missing | unknown
    confidence: str  # low | medium | high

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class AuthModel:
    auth_model_id: str
    auth_mechanisms: tuple[str, ...]
    roles: tuple[str, ...]
    route_auth: tuple[RouteAuth, ...]
    limitations: tuple[str, ...]
    schema_version: str = SCHEMA_VERSION

    def validate(self) -> None:
        for mechanism in self.auth_mechanisms:
            if mechanism not in AUTH_MECHANISMS:
                raise SurfaceModelError(f"invalid auth mechanism: {mechanism!r}")
        for ra in self.route_auth:
            if ra.ownership_check not in ("present", "missing", "unknown"):
                raise SurfaceModelError(f"invalid ownership_check: {ra.ownership_check!r}")

    def to_dict(self) -> dict[str, object]:
        return {
            "auth_model_id": self.auth_model_id,
            "schema_version": self.schema_version,
            "auth_mechanisms": list(self.auth_mechanisms),
            "roles": list(self.roles),
            "route_auth": [ra.to_dict() for ra in self.route_auth],
            "limitations": list(self.limitations),
        }


def auth_model_from_dict(item: dict[str, object]) -> AuthModel:
    route_auth = tuple(
        RouteAuth(
            route_id=str(r["route_id"]), required_role=str(r.get("required_role", "unknown")),
            ownership_check=str(r.get("ownership_check", "unknown")),
            confidence=str(r.get("confidence", "low")),
        )
        for r in cast("list[dict[str, object]]", item.get("route_auth", []))
    )
    return AuthModel(
        auth_model_id=str(item["auth_model_id"]),
        auth_mechanisms=tuple(
            str(m) for m in cast("list[object]", item.get("auth_mechanisms", []))),
        roles=tuple(str(r) for r in cast("list[object]", item.get("roles", []))),
        route_auth=route_auth,
        limitations=tuple(str(x) for x in cast("list[object]", item.get("limitations", []))),
        schema_version=str(item.get("schema_version", SCHEMA_VERSION)),
    )


TWIN_BACKENDS: tuple[str, ...] = ("local-sim", "local-container", "hardened-container")


@dataclass(frozen=True, slots=True)
class TwinManifest:
    twin_id: str
    repo_ref_hash: str
    backend: str
    services: tuple[str, ...]
    routes_hash: str
    auth_model_hash: str
    data_model_hash: str
    seed_data_hash: str
    policy_hash: str
    limitations: tuple[str, ...]
    status: str = "created"
    twin_manifest_version: str = "1.0"

    def validate(self) -> None:
        if self.backend not in TWIN_BACKENDS:
            raise SurfaceModelError(f"invalid backend: {self.backend!r}")

    def to_dict(self) -> dict[str, object]:
        return {
            "twin_manifest_version": self.twin_manifest_version,
            "twin_id": self.twin_id,
            "repo_ref_hash": self.repo_ref_hash,
            "backend": self.backend,
            "status": self.status,
            "services": list(self.services),
            "routes_hash": self.routes_hash,
            "auth_model_hash": self.auth_model_hash,
            "data_model_hash": self.data_model_hash,
            "seed_data_hash": self.seed_data_hash,
            "policy_hash": self.policy_hash,
            "limitations": list(self.limitations),
        }

    def to_public_dict(self) -> dict[str, object]:
        return self.to_dict()


def twin_manifest_from_dict(item: dict[str, object]) -> TwinManifest:
    return TwinManifest(
        twin_id=str(item["twin_id"]), repo_ref_hash=str(item["repo_ref_hash"]),
        backend=str(item.get("backend", "local-sim")),
        services=tuple(str(s) for s in cast("list[object]", item.get("services", []))),
        routes_hash=str(item.get("routes_hash", "")),
        auth_model_hash=str(item.get("auth_model_hash", "")),
        data_model_hash=str(item.get("data_model_hash", "")),
        seed_data_hash=str(item.get("seed_data_hash", "")),
        policy_hash=str(item.get("policy_hash", "")),
        limitations=tuple(str(x) for x in cast("list[object]", item.get("limitations", []))),
        status=str(item.get("status", "created")),
        twin_manifest_version=str(item.get("twin_manifest_version", "1.0")),
    )


OBJECT_CATEGORIES: tuple[str, ...] = (
    "user", "account", "order", "payment", "document", "secret", "unknown",
)


@dataclass(frozen=True, slots=True)
class ObjectType:
    object_type_id: str
    category: str
    owner_field_present: bool
    sensitive: bool

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class Relationship:
    from_type: str
    to_type: str
    relationship: str  # owns | references | unknown

    def to_dict(self) -> dict[str, object]:
        return {"from": self.from_type, "to": self.to_type, "relationship": self.relationship}


@dataclass(frozen=True, slots=True)
class DataModel:
    data_model_id: str
    object_types: tuple[ObjectType, ...]
    relationships: tuple[Relationship, ...]
    schema_version: str = SCHEMA_VERSION

    def validate(self) -> None:
        for obj in self.object_types:
            if obj.category not in OBJECT_CATEGORIES:
                raise SurfaceModelError(f"invalid object category: {obj.category!r}")

    def to_dict(self) -> dict[str, object]:
        return {
            "data_model_id": self.data_model_id,
            "schema_version": self.schema_version,
            "object_types": [o.to_dict() for o in self.object_types],
            "relationships": [r.to_dict() for r in self.relationships],
        }


def data_model_from_dict(item: dict[str, object]) -> DataModel:
    object_types = tuple(
        ObjectType(
            object_type_id=str(o["object_type_id"]), category=str(o["category"]),
            owner_field_present=bool(o.get("owner_field_present", False)),
            sensitive=bool(o.get("sensitive", False)),
        )
        for o in cast("list[dict[str, object]]", item.get("object_types", []))
    )
    relationships = tuple(
        Relationship(
            from_type=str(r.get("from", "")), to_type=str(r.get("to", "")),
            relationship=str(r.get("relationship", "unknown")),
        )
        for r in cast("list[dict[str, object]]", item.get("relationships", []))
    )
    return DataModel(
        data_model_id=str(item["data_model_id"]), object_types=object_types,
        relationships=relationships,
        schema_version=str(item.get("schema_version", SCHEMA_VERSION)),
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
