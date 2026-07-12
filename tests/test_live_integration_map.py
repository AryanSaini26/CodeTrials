"""Batch 1: v3.4 live GitHub + CI pilot bridge integration map."""

from __future__ import annotations

from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DOC = REPO / "docs/engineering/v3.4-live-integration-map.md"


def _text() -> str:
    assert DOC.is_file()
    return " ".join(DOC.read_text(encoding="utf-8").lower().split())


def test_live_integration_map_exists_and_names_reuse() -> None:
    text = _text()

    for marker in (
        "src/codetrials/change/record.py",
        "src/codetrials/change/policy.py",
        "src/codetrials/change/proof.py",
        "src/codetrials/change/github_artifacts.py",
        "src/codetrials/sensor/github.py",
        "src/codetrials/pilot/github_app.py",
        "src/codetrials/gateway/common.py",
        "frontend/lib/privacy.ts",
    ):
        assert marker in text
    assert "src/codetrials/live/" in text
    assert "only a bridge" in text


def test_live_boundaries_are_source_free_and_confirm_gated() -> None:
    text = _text()

    for forbidden in (
        "raw diffs",
        "raw github webhook bodies",
        "repo names",
        "branch names",
        "file paths",
        "urls",
        "usernames",
        "emails",
        "secrets",
        "private key material",
    ):
        assert forbidden in text
    assert "--dry-run" in text
    assert "--confirm" in text
    assert "never call github" in text
    assert "tests use fixtures or mocked transports only" in text


def test_live_duplicate_risks_and_north_star_path() -> None:
    text = _text()

    assert "must not create a second assurance engine" in text
    assert "must not rebuild" in text
    assert "fabricating customers" in text
    for command in (
        "codetrials live init",
        "codetrials live github app manifest",
        "codetrials live webhook replay-fixture",
        "codetrials live assurance run",
        "codetrials live checks preview",
        "codetrials live pr-comment preview",
        "codetrials live ci github-actions generate",
        "codetrials live pilot package",
        "codetrials live-benchmark run all",
        "codetrials v3.4 readiness",
    ):
        assert command in text
