"""Readiness checks for the configured auth mode."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from codetrials.auth.config import AUTH_MODES, load_auth_config


@dataclass(frozen=True, slots=True)
class AuthCheck:
    name: str
    ok: bool
    detail: str


def auth_doctor(repo_root: Path) -> list[AuthCheck]:
    config = load_auth_config(repo_root)
    checks: list[AuthCheck] = []

    checks.append(
        AuthCheck(
            "mode",
            config.mode in AUTH_MODES,
            f"auth mode is {config.mode!r}",
        )
    )
    # Local token always works.
    checks.append(AuthCheck("local-token", True, "local token auth is always available"))

    if config.mode == "oidc":
        for label, env in (
            ("issuer", config.oidc.issuer_url_env),
            ("client-id", config.oidc.client_id_env),
            ("client-secret", config.oidc.client_secret_env),
        ):
            present = bool(os.environ.get(env))
            checks.append(
                AuthCheck(
                    f"oidc-{label}",
                    present,
                    f"{env} is {'set' if present else 'not set'}",
                )
            )
        checks.append(
            AuthCheck(
                "oidc-allowed-domains",
                bool(config.oidc.allowed_domains),
                f"{len(config.oidc.allowed_domains)} allowed domain(s) configured",
            )
        )
    return checks
