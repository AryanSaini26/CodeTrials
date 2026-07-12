"""Local GitHub App config validation without storing secrets."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal, cast

import yaml
from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

from codetrials.change.common import find_forbidden_keys
from codetrials.risk import scan_and_redact


class GitHubConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    app_id_env: str = "CODETRIALS_GITHUB_APP_ID"
    private_key_path_env: str = "CODETRIALS_GITHUB_PRIVATE_KEY_PATH"
    webhook_secret_env: str = "CODETRIALS_GITHUB_WEBHOOK_SECRET"
    installation_id_env: str = "CODETRIALS_GITHUB_INSTALLATION_ID"
    default_owner_hash: str | None = None
    default_repo_hash: str | None = None
    publish_mode: Literal["dry_run"] = "dry_run"

    @field_validator(
        "app_id_env",
        "private_key_path_env",
        "webhook_secret_env",
        "installation_id_env",
    )
    @classmethod
    def env_name_only(cls, value: str) -> str:
        if not value.isidentifier() or value.upper() != value:
            raise ValueError("must be an uppercase environment variable name")
        if _looks_secret(value):
            raise ValueError("must name an environment variable, not contain a secret value")
        return value


def _looks_secret(value: str) -> bool:
    redacted = scan_and_redact(value, "github-config.yaml")
    markers = ("PRIVATE KEY", "ghp_", "github_pat_", "sk-", "token=", "password=")
    return bool(redacted.matches) or any(marker.lower() in value.lower() for marker in markers)


def default_config() -> GitHubConfig:
    return GitHubConfig()


def render_config(config: GitHubConfig | None = None) -> str:
    active = config or default_config()
    return yaml.safe_dump(
        active.model_dump(mode="json", exclude_none=True),
        sort_keys=False,
        default_flow_style=False,
    )


def parse_config(text: str, *, source: str = "github-config.yaml") -> GitHubConfig:
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError as error:
        raise ValueError(f"{source}: invalid YAML: {error}") from error
    if not isinstance(raw, dict):
        raise ValueError(f"{source}: GitHub config must be a YAML mapping")
    try:
        config = GitHubConfig.model_validate(cast("dict[str, object]", raw))
    except ValidationError as error:
        raise ValueError(f"{source}: invalid GitHub config: {error}") from error
    forbidden = find_forbidden_keys(config.model_dump(mode="json", exclude_none=True))
    if forbidden:
        raise ValueError(f"{source}: forbidden private fields: {', '.join(sorted(forbidden))}")
    return config


def load_config(path: Path) -> GitHubConfig:
    return parse_config(path.read_text(encoding="utf-8"), source=str(path))


def write_default_config(path: Path) -> GitHubConfig:
    config = default_config()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_config(config), encoding="utf-8")
    return config


def doctor(config: GitHubConfig, *, environ: dict[str, str] | None = None) -> dict[str, object]:
    env = environ if environ is not None else dict(os.environ)
    checks: list[dict[str, object]] = []
    for name, env_name, required in (
        ("app id env", config.app_id_env, True),
        ("private key path env", config.private_key_path_env, True),
        ("webhook secret env", config.webhook_secret_env, True),
        ("installation id env", config.installation_id_env, False),
    ):
        present = env_name in env and bool(env[env_name])
        checks.append({
            "name": name,
            "env_name": env_name,
            "required": required,
            "present": present,
            "detail": f"{env_name} configured" if present else f"set {env_name}",
        })
    key_env = config.private_key_path_env
    key_path_value = env.get(key_env)
    if key_path_value:
        key_path = Path(key_path_value)
        checks.append({
            "name": "private key path exists",
            "env_name": key_env,
            "required": True,
            "present": key_path.is_file(),
            "detail": "path exists; key contents were not read" if key_path.is_file() else (
                "private key path does not exist"),
        })
    blocking = [
        check["name"] for check in checks
        if bool(check["required"]) and not bool(check["present"])
    ]
    return {
        "schema_version": "3.4",
        "state": "github_config_valid" if not blocking else "github_config_invalid",
        "blocking": blocking,
        "checks": checks,
        "publish_mode": config.publish_mode,
        "label": "pilot_candidate",
        "privacy": "source-free GitHub config doctor; env names only, no secret values",
    }
