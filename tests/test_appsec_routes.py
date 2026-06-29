"""Tests for framework route discovery (Phase 4). Safe fixtures only."""

from __future__ import annotations

from pathlib import Path

from codetrials.appsec_twin.routes import discover_routes

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "appsec"


def test_fastapi_routes() -> None:
    routes = discover_routes(_FIX / "fastapi-app")
    assert routes
    categories = {r.endpoint_category for r in routes}
    assert "user_object" in categories  # /users/{id}/documents/{id}
    assert "admin" in categories        # /admin/users
    assert all(r.framework == "fastapi" for r in routes)


def test_flask_routes() -> None:
    routes = discover_routes(_FIX / "flask-app")
    assert any(r.endpoint_category == "auth" for r in routes)   # /login
    assert any(r.framework == "flask" for r in routes)


def test_express_routes() -> None:
    routes = discover_routes(_FIX / "express-app")
    methods = {(r.method, r.endpoint_category) for r in routes}
    assert ("GET", "user_object") in methods or any(
        r.endpoint_category == "user_object" for r in routes
    )
    assert any(r.endpoint_category == "admin" for r in routes)


def test_openapi_routes() -> None:
    routes = discover_routes(_FIX / "openapi-app")
    assert routes
    assert any(r.endpoint_category == "admin" for r in routes)
    # The /accounts/{accountId} GET is secured.
    assert any(r.auth_required == "yes" for r in routes)


def test_graphql_operations() -> None:
    routes = discover_routes(_FIX / "graphql-app")
    assert routes
    assert all(r.framework == "graphql" for r in routes)
    methods = {r.method for r in routes}
    assert "GET" in methods and "POST" in methods  # Query + Mutation


def test_endpoint_hashes_stable() -> None:
    a = discover_routes(_FIX / "fastapi-app")
    b = discover_routes(_FIX / "fastapi-app")
    assert {r.route_id for r in a} == {r.route_id for r in b}


def test_routes_exclude_raw_paths() -> None:
    routes = discover_routes(_FIX / "fastapi-app")
    blob = str([r.to_dict() for r in routes])
    assert "/users/" not in blob
    assert "/admin/" not in blob
    assert all(len(r.endpoint_hash) == 64 for r in routes)
