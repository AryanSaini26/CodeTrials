"""Strict source-free configuration for MCP Trust (v3.5)."""

from __future__ import annotations

from pathlib import Path
from typing import Literal, cast

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from codetrials.change.common import find_forbidden_keys


class McpTrustInventoryConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: Literal["fixture"] = "fixture"


class McpTrustAuthConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    require_auth_for_remote: bool = True


class McpTrustDescriptorConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scan_metadata: bool = True
    store_raw_descriptions: bool = False


class McpTrustDriftConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    compare_hashes_only: bool = True


class McpTrustConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: Literal["1.0"] = "1.0"
    mode: Literal["fixture_first"] = "fixture_first"
    privacy_profile: Literal["source_free"] = "source_free"
    default_live_mode: Literal["dry_run"] = "dry_run"
    allow_live_discovery: bool = False
    allow_live_assessments: bool = False
    policy_profile: Literal["default"] = "default"
    inventory: McpTrustInventoryConfig = Field(default_factory=McpTrustInventoryConfig)
    auth: McpTrustAuthConfig = Field(default_factory=McpTrustAuthConfig)
    descriptors: McpTrustDescriptorConfig = Field(default_factory=McpTrustDescriptorConfig)
    drift: McpTrustDriftConfig = Field(default_factory=McpTrustDriftConfig)

    @model_validator(mode="after")
    def enforce_safe_defaults(self) -> McpTrustConfig:
        if self.allow_live_discovery:
            raise ValueError("allow_live_discovery must remain false for fixture-first MCP Trust")
        if self.allow_live_assessments:
            raise ValueError("allow_live_assessments must remain false for fixture-first MCP Trust")
        if self.descriptors.store_raw_descriptions:
            raise ValueError("descriptors.store_raw_descriptions must remain false")
        if not self.drift.compare_hashes_only:
            raise ValueError("drift.compare_hashes_only must remain true")
        return self


def default_config() -> McpTrustConfig:
    return McpTrustConfig()


def render_config(config: McpTrustConfig | None = None) -> str:
    active = config or default_config()
    return yaml.safe_dump(
        active.model_dump(mode="json"),
        sort_keys=False,
        default_flow_style=False,
    )


def parse_config(text: str, *, source: str = "mcp-trust-config.yaml") -> McpTrustConfig:
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError as error:
        raise ValueError(f"{source}: invalid YAML: {error}") from error
    if not isinstance(raw, dict):
        raise ValueError(f"{source}: MCP Trust config must be a YAML mapping")
    try:
        config = McpTrustConfig.model_validate(cast("dict[str, object]", raw))
    except ValidationError as error:
        raise ValueError(f"{source}: invalid MCP Trust config: {error}") from error
    forbidden = find_forbidden_keys(config.model_dump(mode="json"))
    if forbidden:
        raise ValueError(f"{source}: forbidden private fields: {', '.join(sorted(forbidden))}")
    return config


def load_config(path: Path) -> McpTrustConfig:
    return parse_config(path.read_text(encoding="utf-8"), source=str(path))


def write_default_config(path: Path) -> McpTrustConfig:
    config = default_config()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_config(config), encoding="utf-8")
    return config
