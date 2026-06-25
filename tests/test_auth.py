from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.auth import (
    AuthConfig,
    OIDCConfig,
    OIDCError,
    auth_doctor,
    load_auth_config,
    load_session,
    make_mock_id_token,
    map_membership,
    save_auth_config,
    save_session,
    verify_id_token,
)

_SECRET = "test-client-secret"


def test_configure_roundtrip(tmp_path: Path) -> None:
    config = AuthConfig(mode="oidc", oidc=OIDCConfig(allowed_domains=["example.com"]))
    save_auth_config(tmp_path, config)
    loaded = load_auth_config(tmp_path)
    assert loaded.mode == "oidc"
    assert loaded.oidc.allowed_domains == ["example.com"]


def test_config_never_stores_secret(tmp_path: Path) -> None:
    save_auth_config(tmp_path, AuthConfig(mode="oidc"))
    text = (tmp_path / ".codetrials" / "auth.yaml").read_text(encoding="utf-8")
    assert _SECRET not in text
    assert "client_secret_env" in text  # only the env var *name* is stored


def test_mock_token_verifies_and_maps_domain() -> None:
    token = make_mock_id_token(_SECRET, subject="u1", email="dev@example.com")
    identity = verify_id_token(token, _SECRET)
    assert identity.email == "dev@example.com"
    assert identity.domain == "example.com"
    assert map_membership(identity, ["example.com"]) == "viewer"


def test_disallowed_domain_blocked() -> None:
    token = make_mock_id_token(_SECRET, subject="u1", email="x@evil.com")
    identity = verify_id_token(token, _SECRET)
    with pytest.raises(OIDCError):
        map_membership(identity, ["example.com"])


def test_bad_signature_rejected() -> None:
    token = make_mock_id_token(_SECRET, subject="u1", email="dev@example.com")
    with pytest.raises(OIDCError):
        verify_id_token(token, "wrong-secret")


def test_expired_token_rejected() -> None:
    token = make_mock_id_token(_SECRET, subject="u1", email="d@example.com", expires_in=-10)
    with pytest.raises(OIDCError):
        verify_id_token(token, _SECRET)


def test_session_roundtrip(tmp_path: Path) -> None:
    token = make_mock_id_token(_SECRET, subject="u1", email="dev@example.com")
    identity = verify_id_token(token, _SECRET)
    save_session(tmp_path, identity, "viewer")
    session = load_session(tmp_path)
    assert session is not None
    assert session["email"] == "dev@example.com"
    assert session["role"] == "viewer"


def test_doctor_local_token_always_ok(tmp_path: Path) -> None:
    checks = {c.name: c for c in auth_doctor(tmp_path)}
    assert checks["local-token"].ok


def test_doctor_flags_missing_oidc_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CODETRIALS_OIDC_CLIENT_SECRET", raising=False)
    save_auth_config(tmp_path, AuthConfig(mode="oidc"))
    checks = {c.name: c for c in auth_doctor(tmp_path)}
    assert checks["oidc-client-secret"].ok is False
