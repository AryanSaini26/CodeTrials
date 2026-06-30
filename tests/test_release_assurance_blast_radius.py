"""Tests for the release blast-radius analyzer (Phase 6)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.release_assurance.blast_radius import build_blast_radius, explain_blast_radius
from codetrials.release_assurance.collect import pr_header
from codetrials.release_assurance.service_map import build_service_map

_FIXDIR = Path(__file__).resolve().parents[1] / "fixtures" / "releases"


def _blast(name: str):
    payload = json.loads((_FIXDIR / name).read_text(encoding="utf-8"))
    header = pr_header(payload)
    return build_blast_radius(header, build_service_map(header).to_dict())


def test_docs_change_low() -> None:
    blast = _blast("safe-docs-change.json")
    assert blast.overall == "low"
    assert blast.auth_changed is False
    assert blast.payment_changed is False


def test_payment_change_high() -> None:
    blast = _blast("ai-pr-payment-change.json")
    assert blast.overall in ("medium", "high")
    assert blast.payment_changed is True
    assert blast.feature_flag_present is True
    assert blast.rollback_available is True


def test_auth_change_high() -> None:
    blast = _blast("ai-auth-change.json")
    assert blast.overall == "high"
    assert blast.auth_changed is True
    assert blast.database_migration_changed is True
    assert blast.rollback_available is False


def test_public_safe() -> None:
    blob = json.dumps(_blast("ai-pr-payment-change.json").to_dict())
    for forbidden in ("file_path", "/users/", "repo_name", "username"):
        assert forbidden not in blob


def test_explain() -> None:
    text = explain_blast_radius(_blast("ai-auth-change.json"))
    assert "Blast radius" in text
    assert "auth" in text
