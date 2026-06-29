"""Tests for the auth/authorization model (Phase 5). Safe fixtures only."""

from __future__ import annotations

from pathlib import Path

from codetrials.appsec_twin.auth import explain_auth_model, infer_auth_model
from codetrials.appsec_twin.model import auth_model_from_dict

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "appsec"


def test_fastapi_decorator_auth_detected() -> None:
    model = infer_auth_model(_FIX / "fastapi-app")
    model.validate()
    # The protected document route (Depends) is detected as requiring a user role.
    roles = {ra.required_role for ra in model.route_auth}
    assert "user" in roles or "admin" in roles


def test_admin_route_requires_admin() -> None:
    model = infer_auth_model(_FIX / "fastapi-app")
    # /admin/users -> admin role.
    assert any(ra.required_role == "admin" for ra in model.route_auth)


def test_missing_ownership_check_detected() -> None:
    model = infer_auth_model(_FIX / "fastapi-app")
    # The IDOR document route has no ownership check in the fixture.
    assert any(ra.ownership_check == "missing" for ra in model.route_auth)


def test_express_middleware_auth_detected() -> None:
    model = infer_auth_model(_FIX / "express-app")
    # requireAuth middleware on /api/users/:id.
    assert any(ra.required_role in ("user", "admin") for ra in model.route_auth)


def test_unprotected_route_unknown() -> None:
    model = infer_auth_model(_FIX / "flask-app")
    assert any(ra.required_role == "unknown" for ra in model.route_auth)


def test_explain_and_roundtrip() -> None:
    model = infer_auth_model(_FIX / "fastapi-app")
    text = explain_auth_model(model)
    assert "Auth model" in text
    assert auth_model_from_dict(model.to_dict()).to_dict() == model.to_dict()


def test_no_raw_paths_in_model() -> None:
    model = infer_auth_model(_FIX / "fastapi-app")
    assert "/admin/" not in str(model.to_dict())
