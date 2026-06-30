"""Tests for the AppSec demo repository generator (Phase 31)."""

from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.appsec_twin.auth import infer_auth_model
from codetrials.appsec_twin.demo_repo import TEMPLATES, create_demo_repo
from codetrials.appsec_twin.discover import discover_surface


def test_all_templates_generate(tmp_path: Path) -> None:
    for template in TEMPLATES:
        out = create_demo_repo(template, tmp_path / template)
        assert (out / "README.md").is_file()
        assert "do not deploy" in (out / "README.md").read_text(encoding="utf-8")


def test_unknown_template_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="unknown template"):
        create_demo_repo("nope", tmp_path / "x")


def test_generated_repo_is_discoverable(tmp_path: Path) -> None:
    out = create_demo_repo("fastapi-idor", tmp_path / "idor")
    surface = discover_surface(out)
    assert len(surface.routes) >= 1
    auth = infer_auth_model(out)
    assert auth.route_auth


def test_no_real_secrets(tmp_path: Path) -> None:
    out = create_demo_repo("flask-sqli", tmp_path / "sqli")
    text = (out / "app.py").read_text(encoding="utf-8")
    assert "AKIA" not in text
