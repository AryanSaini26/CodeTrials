"""Tests for the release demo repo and fixture generator (Phase 29)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from codetrials.release_assurance.collect import collect_from_payload, pr_header
from codetrials.release_assurance.demo_repo import (
    SCENARIOS,
    TEMPLATES,
    build_demo_fixture,
    create_demo_fixture,
    create_demo_repo,
)


def test_all_templates_generate(tmp_path: Path) -> None:
    for template in TEMPLATES:
        out = create_demo_repo(template, tmp_path / template)
        assert (out / "README.md").is_file()
        assert "not for deployment" in (out / "README.md").read_text(encoding="utf-8")


def test_unknown_template(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="unknown template"):
        create_demo_repo("nope", tmp_path / "x")


def test_fixtures_are_collectable() -> None:
    for scenario in SCENARIOS:
        fixture = build_demo_fixture(scenario)
        context = collect_from_payload(fixture)
        header = pr_header(fixture)
        assert context.evidence_context_id.startswith("ctevd_")
        assert header["change_type"] == "ai_generated"


def test_payment_fixture_has_telemetry() -> None:
    fixture = build_demo_fixture("ai-payment-regression")
    assert fixture["telemetry"] == "payment-regression"


def test_create_fixture_file(tmp_path: Path) -> None:
    path = create_demo_fixture("ai-payment-regression", tmp_path)
    assert path.is_file()
    loaded = json.loads(path.read_text(encoding="utf-8"))
    assert "pr" in loaded and "evidence" in loaded


def test_deterministic() -> None:
    assert build_demo_fixture("safe-docs") == build_demo_fixture("safe-docs")


def test_public_safe() -> None:
    blob = json.dumps(build_demo_fixture("ai-payment-regression"))
    for forbidden in ("https://", "/users/", "customer", "real_secret"):
        assert forbidden not in blob
