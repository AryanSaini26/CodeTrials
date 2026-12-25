"""Production Pilot Runtime configuration schema (v2.7)."""

from __future__ import annotations

from pathlib import Path
from typing import Literal, cast

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

PilotMode = Literal["observe_only", "warn", "enforce"]
DeploymentTarget = Literal["docker-compose", "helm"]
Toggle = Literal["enabled", "disabled"]
DownstreamToggle = Literal["enabled", "disabled", "optional"]


class PilotIntegrations(BaseModel):
    model_config = ConfigDict(extra="forbid")

    github_app: Toggle = "enabled"
    github_webhooks: Toggle = "enabled"
    mcp_sensor: Toggle = "enabled"
    github_actions: Toggle = "enabled"
    secrets_fixture: Toggle = "enabled"


class PilotDownstream(BaseModel):
    model_config = ConfigDict(extra="forbid")

    gateway: DownstreamToggle = "enabled"
    adr: DownstreamToggle = "enabled"
    trust: DownstreamToggle = "enabled"
    redteam: DownstreamToggle = "optional"


class PilotConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: Literal["1.0"] = "1.0"
    mode: PilotMode = "observe_only"
    deployment_target: DeploymentTarget = "docker-compose"
    privacy_profile: Literal["source-free"] = "source-free"
    integrations: PilotIntegrations = Field(default_factory=PilotIntegrations)
    downstream: PilotDownstream = Field(default_factory=PilotDownstream)

    @field_validator("mode")
    @classmethod
    def observe_first(cls, value: PilotMode) -> PilotMode:
        if value not in ("observe_only", "warn", "enforce"):
            raise ValueError("mode must be observe_only, warn, or enforce")
        return value


def default_pilot_config() -> PilotConfig:
    return PilotConfig()


def render_pilot_config(config: PilotConfig | None = None) -> str:
    """Render a stable, editable YAML pilot config."""
    active = config or default_pilot_config()
    return yaml.safe_dump(
        active.model_dump(mode="json"),
        sort_keys=False,
        default_flow_style=False,
    )


def load_pilot_config(path: Path) -> PilotConfig:
    return parse_pilot_config(path.read_text(encoding="utf-8"), source=str(path))


def parse_pilot_config(text: str, *, source: str = "pilot-config.yaml") -> PilotConfig:
    try:
        document = yaml.safe_load(text)
    except yaml.YAMLError as error:
        raise ValueError(f"{source}: invalid YAML: {error}") from error
    if not isinstance(document, dict):
        raise ValueError(f"{source}: pilot config must be a YAML mapping")
    try:
        return PilotConfig.model_validate(cast("dict[str, object]", document))
    except ValidationError as error:
        raise ValueError(f"{source}: invalid pilot config: {error}") from error


def write_default_pilot_config(path: Path) -> PilotConfig:
    config = default_pilot_config()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_pilot_config(config), encoding="utf-8")
    return config
