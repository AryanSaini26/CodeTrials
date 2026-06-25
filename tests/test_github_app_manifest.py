from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.integrations.github_app import (
    app_doctor,
    app_manifest,
    first_run_checklist,
    install_url,
)


def test_manifest_has_required_fields() -> None:
    manifest = app_manifest(webhook_url="https://x.test/webhook")
    assert manifest["name"] == "CodeTrials"
    assert manifest["hook_attributes"] == {"url": "https://x.test/webhook", "active": True}
    events = manifest["default_events"]
    assert isinstance(events, list)
    assert "pull_request" in events
    perms = manifest["default_permissions"]
    assert isinstance(perms, dict)
    assert perms["checks"] == "write"


def test_doctor_reports_fixture(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GITHUB_APP_WEBHOOK_SECRET", raising=False)
    (tmp_path / "fixtures").mkdir()
    (tmp_path / "fixtures" / "pull_request.json").write_text("{}", encoding="utf-8")
    checks = {c.name: c for c in app_doctor(tmp_path)}
    assert checks["fixture"].ok
    assert checks["webhook-secret"].ok is False


def test_doctor_detects_secret(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GITHUB_APP_WEBHOOK_SECRET", "s3cret")
    checks = {c.name: c for c in app_doctor(tmp_path)}
    assert checks["webhook-secret"].ok


def test_install_url() -> None:
    assert install_url("codetrials").endswith("/apps/codetrials/installations/new")


def test_first_run_checklist() -> None:
    checklist = first_run_checklist()
    assert "first run" in checklist.lower()
    assert "without uploading source" in checklist
