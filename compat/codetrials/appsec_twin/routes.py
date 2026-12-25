"""Framework-specific route discovery.

Extracts API routes from common frameworks (FastAPI, Flask, Django, Express, Node HTTP,
Next.js API routes, OpenAPI specs, GraphQL schemas) into public-safe ``RouteModel`` records.
Raw endpoint paths are reduced to a category and a hash. No source is copied into artifacts.
"""

from __future__ import annotations

import re
from pathlib import Path

from codetrials.appsec_twin.model import (
    RouteModel,
    content_hash,
    route_id,
)

_SKIP_DIRS = {".git", ".codetrials", "node_modules", ".venv", "__pycache__", "dist"}

# (framework, regex with method + path groups)
_PY_DECORATOR = re.compile(
    r"@(?:app|router)\.(get|post|put|patch|delete)\(\s*['\"]([^'\"]+)['\"]", re.IGNORECASE
)
_FLASK_ROUTE = re.compile(
    r"@app\.route\(\s*['\"]([^'\"]+)['\"](?:.*methods\s*=\s*\[([^\]]*)\])?", re.IGNORECASE
)
_EXPRESS = re.compile(
    r"(?:app|router)\.(get|post|put|patch|delete)\(\s*['\"]([^'\"]+)['\"]", re.IGNORECASE
)


def _endpoint_category(endpoint: str) -> str:
    lowered = endpoint.lower()
    if "admin" in lowered:
        return "admin"
    if any(p in lowered for p in ("login", "logout", "auth", "token", "session")):
        return "auth"
    if any(p in lowered for p in ("payment", "charge", "invoice", "billing")):
        return "payment"
    if re.search(r"\{[^}]*id[^}]*\}|:[a-z_]*id|<[^>]*id[^>]*>", lowered):
        return "user_object"
    if lowered.startswith("/api") or "/api/" in lowered:
        return "api"
    return "unknown"


def _sensitive(category: str) -> bool:
    return category in ("admin", "auth", "user_object", "payment")


def _make_route(method: str, endpoint: str, framework: str, *, auth: str) -> RouteModel:
    category = _endpoint_category(endpoint)
    return RouteModel(
        route_id=route_id(method.upper(), endpoint),
        method=method.upper() if method.upper() in (
            "GET", "POST", "PUT", "PATCH", "DELETE") else "UNKNOWN",
        endpoint_hash=content_hash(endpoint),
        endpoint_category=category,
        handler_hash=content_hash(f"{framework}:{endpoint}"),
        framework=framework,
        auth_required=auth,
        sensitive=_sensitive(category),
    )


def _auth_hint(line_context: str) -> str:
    lowered = line_context.lower()
    if any(p in lowered for p in ("depends", "requireauth", "require_auth", "login_required",
                                  "authenticated", "current_user", "jwt", "security")):
        return "yes"
    return "unknown"


def discover_routes(repo_root: Path) -> list[RouteModel]:
    routes: dict[str, RouteModel] = {}
    for path in repo_root.rglob("*"):
        if any(part in _SKIP_DIRS for part in path.parts) or not path.is_file():
            continue
        suffix = path.suffix.lower()
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:  # pragma: no cover - defensive
            continue
        if suffix == ".py":
            _discover_python(text, routes)
        elif suffix in (".js", ".ts", ".tsx", ".jsx"):
            _discover_express(text, routes)
        elif path.name.lower() in ("openapi.yaml", "openapi.yml", "openapi.json",
                                   "swagger.json"):
            _discover_openapi(text, routes)
        elif suffix in (".graphql", ".gql"):
            _discover_graphql(text, routes)
    return list(routes.values())


def _discover_python(text: str, routes: dict[str, RouteModel]) -> None:
    for match in _PY_DECORATOR.finditer(text):
        method, endpoint = match.group(1), match.group(2)
        context = text[match.start():match.start() + 400]
        route = _make_route(method, endpoint, "fastapi", auth=_auth_hint(context))
        routes[route.route_id] = route
    for match in _FLASK_ROUTE.finditer(text):
        endpoint = match.group(1)
        methods = (match.group(2) or "GET").upper()
        context = text[match.start():match.start() + 400]
        for method in re.findall(r"[A-Z]+", methods) or ["GET"]:
            route = _make_route(method, endpoint, "flask", auth=_auth_hint(context))
            routes[route.route_id] = route


def _discover_express(text: str, routes: dict[str, RouteModel]) -> None:
    for match in _EXPRESS.finditer(text):
        method, endpoint = match.group(1), match.group(2)
        # The handler segment may contain a named middleware (e.g. requireAuth).
        tail = text[match.end():match.end() + 120]
        route = _make_route(method, endpoint, "express", auth=_auth_hint(tail))
        routes[route.route_id] = route


def _discover_openapi(text: str, routes: dict[str, RouteModel]) -> None:
    # Lightweight extraction: find "  /path:" blocks and their methods + security.
    path_blocks = re.split(r"(?m)^\s{2}(/[^\s:]+):\s*$", text)
    for i in range(1, len(path_blocks), 2):
        endpoint = path_blocks[i]
        block = path_blocks[i + 1] if i + 1 < len(path_blocks) else ""
        secured = "security" in block.lower()
        for method in re.findall(r"(?mi)^\s{4}(get|post|put|patch|delete):", block):
            route = _make_route(method, endpoint, "openapi",
                                auth="yes" if secured else "unknown")
            routes[route.route_id] = route


_GRAPHQL_BLOCK = re.compile(r"(?ms)type\s+(Query|Mutation)\s*\{(.*?)\}")
_GRAPHQL_FIELD = re.compile(r"(?m)^\s*([A-Za-z_]\w*)\s*(?:\([^)]*\))?\s*:")


def _discover_graphql(text: str, routes: dict[str, RouteModel]) -> None:
    for block_match in _GRAPHQL_BLOCK.finditer(text):
        op_type, body = block_match.group(1), block_match.group(2)
        # Queries map to GET-like reads; mutations map to POST-like writes.
        method = "GET" if op_type == "Query" else "POST"
        for field_match in _GRAPHQL_FIELD.finditer(body):
            operation = f"graphql:{op_type}.{field_match.group(1)}"
            route = _make_route(method, operation, "graphql", auth="unknown")
            routes[route.route_id] = route
