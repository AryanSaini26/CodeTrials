"""Auth configuration stored at ``.codetrials/auth.yaml``.

Secrets are never stored here — only the **names** of environment variables that
hold them, so the config is safe to commit or share.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import cast

import yaml

AUTH_MODES = ("local-token", "email-magic-link", "oidc", "saml-placeholder")


def _empty_domains() -> list[str]:
    return []


@dataclass(frozen=True, slots=True)
class OIDCConfig:
    issuer_url_env: str = "CODETRIALS_OIDC_ISSUER_URL"
    client_id_env: str = "CODETRIALS_OIDC_CLIENT_ID"
    client_secret_env: str = "CODETRIALS_OIDC_CLIENT_SECRET"
    allowed_domains: list[str] = field(default_factory=_empty_domains)


@dataclass(frozen=True, slots=True)
class AuthConfig:
    mode: str = "local-token"
    oidc: OIDCConfig = field(default_factory=OIDCConfig)


def _config_path(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "auth.yaml"


def load_auth_config(repo_root: Path) -> AuthConfig:
    path = _config_path(repo_root)
    if not path.is_file():
        return AuthConfig()
    raw: object = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        return AuthConfig()
    data = cast("dict[str, object]", raw)
    mode = str(data.get("mode", "local-token"))
    oidc_raw = data.get("oidc")
    oidc = OIDCConfig()
    if isinstance(oidc_raw, dict):
        o = cast("dict[str, object]", oidc_raw)
        domains_raw = o.get("allowed_domains", [])
        domains = (
            [str(d) for d in cast("list[object]", domains_raw)]
            if isinstance(domains_raw, list)
            else []
        )
        oidc = OIDCConfig(
            issuer_url_env=str(o.get("issuer_url_env", OIDCConfig().issuer_url_env)),
            client_id_env=str(o.get("client_id_env", OIDCConfig().client_id_env)),
            client_secret_env=str(o.get("client_secret_env", OIDCConfig().client_secret_env)),
            allowed_domains=domains,
        )
    return AuthConfig(mode=mode, oidc=oidc)


def save_auth_config(repo_root: Path, config: AuthConfig) -> Path:
    path = _config_path(repo_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "auth": {
            "mode": config.mode,
            "oidc": {
                "issuer_url_env": config.oidc.issuer_url_env,
                "client_id_env": config.oidc.client_id_env,
                "client_secret_env": config.oidc.client_secret_env,
                "allowed_domains": list(config.oidc.allowed_domains),
            },
        }
    }
    # Persist under a top-level key but load tolerantly from either shape.
    flat = cast("dict[str, object]", payload["auth"])
    path.write_text(yaml.safe_dump(flat, sort_keys=False), encoding="utf-8")
    return path
