"""Auth and authorization model inference.

Infers an auth-boundary model from framework patterns (decorators, middleware, security
schemes) and the discovered routes: which mechanisms are used, which roles exist, and per
route the required role, whether an ownership check is present, and a confidence. Missing
auth is marked ``missing``/``unknown`` conservatively — never assumed present.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from codetrials.appsec_twin.model import (
    AuthModel,
    RouteAuth,
    RouteModel,
)
from codetrials.appsec_twin.routes import discover_routes

_SKIP_DIRS = {".git", ".codetrials", "node_modules", ".venv", "__pycache__", "dist"}


def _detect_mechanisms(repo_root: Path) -> set[str]:
    mechanisms: set[str] = set()
    for path in repo_root.rglob("*"):
        if any(part in _SKIP_DIRS for part in path.parts) or not path.is_file():
            continue
        if path.suffix.lower() not in (".py", ".ts", ".js", ".tsx", ".jsx", ".yaml", ".yml",
                                       ".json"):
            continue
        try:
            lowered = path.read_text(encoding="utf-8", errors="replace").lower()
        except OSError:  # pragma: no cover - defensive
            continue
        if "jwt" in lowered or "bearer" in lowered:
            mechanisms.add("jwt")
        if "session" in lowered or "cookie" in lowered:
            mechanisms.add("session_cookie")
        if "api_key" in lowered or "apikey" in lowered or "x-api-key" in lowered:
            mechanisms.add("api_key")
        if "oauth" in lowered:
            mechanisms.add("oauth")
    return mechanisms or {"unknown"}


def _ownership_check(route: RouteModel, repo_root: Path) -> str:
    """Heuristic: a user_object route is checked if any handler references ownership."""
    if route.endpoint_category != "user_object":
        return "unknown"
    # Enforcement patterns (a comparison/authorization), not mere field declarations.
    needle = ("current_user.id", "req.user.id", "user_id ==", "== current_user",
              "belongs_to", "authorize(", "check_owner", "assert_owner", "verify_owner")
    for path in repo_root.rglob("*"):
        if any(part in _SKIP_DIRS for part in path.parts) or not path.is_file():
            continue
        if path.suffix.lower() not in (".py", ".ts", ".js", ".tsx", ".jsx"):
            continue
        try:
            lowered = path.read_text(encoding="utf-8", errors="replace").lower()
        except OSError:  # pragma: no cover - defensive
            continue
        if any(n in lowered for n in needle):
            return "present"
    return "missing"


def _required_role(route: RouteModel) -> str:
    if route.endpoint_category == "admin":
        return "admin"
    if route.auth_required == "yes":
        return "user"
    if route.endpoint_category == "auth":
        return "anonymous"
    return "unknown"


def infer_auth_model(repo_root: Path) -> AuthModel:
    routes = discover_routes(repo_root)
    mechanisms = _detect_mechanisms(repo_root)
    route_auth: list[RouteAuth] = []
    limitations: list[str] = []
    for route in routes:
        ownership = _ownership_check(route, repo_root)
        role = _required_role(route)
        confidence = "high" if route.auth_required == "yes" else (
            "medium" if route.endpoint_category in ("admin", "auth") else "low"
        )
        route_auth.append(RouteAuth(route.route_id, role, ownership, confidence))
    if any(r.required_role == "unknown" for r in route_auth):
        limitations.append("some routes have an unknown required role")
    if any(r.ownership_check == "missing" for r in route_auth):
        limitations.append("one or more user-object routes lack a detected ownership check")

    seed = "".join(sorted(r.route_id for r in routes))
    model = AuthModel(
        auth_model_id=f"ctauth_{hashlib.sha256(seed.encode()).hexdigest()[:12]}",
        auth_mechanisms=tuple(sorted(mechanisms)),
        roles=("anonymous", "user", "admin"),
        route_auth=tuple(route_auth),
        limitations=tuple(limitations),
    )
    model.validate()
    return model


def explain_auth_model(model: AuthModel) -> str:
    lines = [
        f"# Auth model {model.auth_model_id}",
        "",
        f"Mechanisms: {', '.join(model.auth_mechanisms)}",
        f"Roles: {', '.join(model.roles)}",
        f"Routes analyzed: {len(model.route_auth)}",
        "",
        "## Per-route",
    ]
    for ra in model.route_auth:
        lines.append(
            f"- {ra.route_id}: role={ra.required_role}, "
            f"ownership={ra.ownership_check} ({ra.confidence} confidence)"
        )
    lines += ["", "## Limitations"]
    lines += [f"- {limit}" for limit in model.limitations] or ["- none"]
    lines.append("")
    return "\n".join(lines)
