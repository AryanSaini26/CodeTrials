"""Tests for deployment provider adapters (Phase 19)."""

from __future__ import annotations

import json

import pytest

from codetrials.release_assurance.providers import (
    DEPLOYMENT_PROVIDERS,
    ProviderError,
    doctor,
    fixture_record,
    list_providers,
)


def test_registry() -> None:
    providers = list_providers()
    for expected in ("github_actions", "vercel", "netlify", "kubernetes", "argo_cd"):
        assert expected in providers


def test_doctor_defaults_to_fixture(monkeypatch: pytest.MonkeyPatch) -> None:
    for env in ("GITHUB_TOKEN", "VERCEL_TOKEN", "ARGOCD_AUTH_TOKEN"):
        monkeypatch.delenv(env, raising=False)
    statuses = {s.provider: s for s in doctor()}
    assert statuses["github_actions"].mode == "fixture"
    assert statuses["github_actions"].available is True


def test_doctor_detects_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VERCEL_TOKEN", "fake")
    statuses = {s.provider: s for s in doctor()}
    assert statuses["vercel"].mode == "live"
    assert "disabled by default" in statuses["vercel"].detail


def test_github_actions_fixture() -> None:
    record = fixture_record("github_actions")
    assert record["mode"] == "fixture"
    assert record["deployment_status_bucket"] == "succeeded"
    assert "no real deployment" in str(record["note"])


def test_kubernetes_and_vercel_fixtures() -> None:
    for provider in ("kubernetes", "vercel", "netlify", "argo_cd"):
        record = fixture_record(provider)
        assert record["provider"] == provider


def test_unknown_provider() -> None:
    with pytest.raises(ProviderError, match="unknown provider"):
        fixture_record("nope")


def test_public_safe() -> None:
    blob = json.dumps(fixture_record("github_actions"))
    for forbidden in ("https://", "token", "password", "/home/"):
        assert forbidden not in blob
    assert len(DEPLOYMENT_PROVIDERS) == 10
