"""Strict source-free configuration for the v3.4 live pilot bridge."""

from __future__ import annotations

from pathlib import Path
from typing import Literal, cast

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from codetrials.change.common import find_forbidden_keys


class LiveGitHubConfigRef(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool = True
    config_path: str = ".codetrials/live/latest/github-config.yaml"


class LiveCiConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    github_actions: bool = True


class LiveFrontendConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_url: str = "http://localhost:3000"


class LiveBackendConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_url: str = "http://localhost:8000"


class LiveConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: Literal["1.0"] = "1.0"
    mode: Literal["local_pilot"] = "local_pilot"
    privacy_profile: Literal["source_free"] = "source_free"
    default_publish_mode: Literal["dry_run"] = "dry_run"
    allow_live_publish: bool = False
    github: LiveGitHubConfigRef = Field(default_factory=LiveGitHubConfigRef)
    ci: LiveCiConfig = Field(default_factory=LiveCiConfig)
    frontend: LiveFrontendConfig = Field(default_factory=LiveFrontendConfig)
    backend: LiveBackendConfig = Field(default_factory=LiveBackendConfig)

    @model_validator(mode="after")
    def enforce_safe_defaults(self) -> LiveConfig:
        if self.allow_live_publish:
            raise ValueError("allow_live_publish must remain false in the local pilot config")
        return self


def default_config() -> LiveConfig:
    return LiveConfig()


def render_config(config: LiveConfig | None = None) -> str:
    active = config or default_config()
    return yaml.safe_dump(
        active.model_dump(mode="json"),
        sort_keys=False,
        default_flow_style=False,
    )


def parse_config(text: str, *, source: str = "live-config.yaml") -> LiveConfig:
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError as error:
        raise ValueError(f"{source}: invalid YAML: {error}") from error
    if not isinstance(raw, dict):
        raise ValueError(f"{source}: live config must be a YAML mapping")
    try:
        config = LiveConfig.model_validate(cast("dict[str, object]", raw))
    except ValidationError as error:
        raise ValueError(f"{source}: invalid live config: {error}") from error
    forbidden = find_forbidden_keys(config.model_dump(mode="json"))
    if forbidden:
        raise ValueError(f"{source}: forbidden private fields: {', '.join(sorted(forbidden))}")
    return config


def load_config(path: Path) -> LiveConfig:
    return parse_config(path.read_text(encoding="utf-8"), source=str(path))


def write_default_config(path: Path) -> LiveConfig:
    config = default_config()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_config(config), encoding="utf-8")
    return config
