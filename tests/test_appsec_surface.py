# pyright: reportOperatorIssue=false
"""Tests for app surface discovery (Phase 3). Safe fixtures only."""

from __future__ import annotations

from pathlib import Path

from codetrials.appsec_twin.discover import discover_surface
from codetrials.appsec_twin.model import surface_from_dict

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "appsec"


def test_fastapi_surface() -> None:
    surface = discover_surface(_FIX / "fastapi-app")
    surface.validate()
    assert "fastapi" in surface.frameworks
    assert "python" in surface.languages
    assert surface.dependency_surfaces >= 1


def test_flask_surface() -> None:
    surface = discover_surface(_FIX / "flask-app")
    assert "flask" in surface.frameworks


def test_express_surface() -> None:
    surface = discover_surface(_FIX / "express-app")
    assert "express" in surface.frameworks
    assert any(lang in surface.languages for lang in ("javascript", "typescript"))


def test_openapi_surface() -> None:
    surface = discover_surface(_FIX / "openapi-app")
    assert "openapi" in surface.frameworks
    assert surface.openapi_specs >= 1


def test_surface_public_dict_excludes_raw_paths() -> None:
    surface = discover_surface(_FIX / "fastapi-app")
    public = surface.to_public_dict()
    blob = str(public)
    assert "main.py" not in blob
    assert "/users/" not in blob  # raw endpoints are hashed
    assert public["route_count"] >= 1


def test_surface_roundtrip() -> None:
    surface = discover_surface(_FIX / "fastapi-app")
    reloaded = surface_from_dict(surface.to_dict())
    assert reloaded.to_dict() == surface.to_dict()


def test_unknown_repo_is_conservative(tmp_path: Path) -> None:
    (tmp_path / "notes.txt").write_text("hello", encoding="utf-8")
    surface = discover_surface(tmp_path)
    assert surface.frameworks == ("unknown",)
