"""Source-free Public Launch Surface configuration.

The market config is intentionally small and strict. It describes the public launch offer,
primary CTA, buyer-persona buckets, site generation options, and founder-led pipeline stages
without embedding names, emails, real URLs, repositories, prompts, logs, diffs, source code,
secrets, customer claims, revenue claims, or production adoption claims.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal, cast

import yaml
from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

CONFIG_VERSION = "1.0"

Offer = Literal["ai_coding_agent_security_assessment"]
PrimaryCta = Literal["request_demo"]
ArtifactLabel = Literal[
    "local_demo",
    "sample",
    "design_partner_candidate",
    "pilot_candidate",
    "paid_assessment_candidate",
]
PrivacyProfile = Literal["source_free"]
Persona = Literal[
    "appsec",
    "platform_lead",
    "developer_productivity",
    "ai_governance",
    "startup_cto",
]
PipelineStage = Literal[
    "target",
    "contacted",
    "discovery",
    "demo",
    "pilot_scoped",
    "proposal_sent",
    "pilot_active",
    "closed_won",
    "closed_lost",
]

DEFAULT_PERSONAS: tuple[Persona, ...] = (
    "appsec",
    "platform_lead",
    "developer_productivity",
    "ai_governance",
    "startup_cto",
)
DEFAULT_PIPELINE_STAGES: tuple[PipelineStage, ...] = (
    "target",
    "contacted",
    "discovery",
    "demo",
    "pilot_scoped",
    "proposal_sent",
    "pilot_active",
    "closed_won",
    "closed_lost",
)


class MarketSiteConfig(BaseModel):
    """Public site generation switches."""

    model_config = ConfigDict(extra="forbid")

    generate_html: bool
    generate_markdown: bool
    include_sample_reports: bool
    include_demo_request_form: bool


class MarketPipelineConfig(BaseModel):
    """Founder-led pipeline stage configuration."""

    model_config = ConfigDict(extra="forbid")

    stages: list[PipelineStage]

    @field_validator("stages")
    @classmethod
    def stages_are_unique(cls, value: list[PipelineStage]) -> list[PipelineStage]:
        if not value:
            raise ValueError("at least one pipeline stage is required")
        if len(value) != len(set(value)):
            raise ValueError("pipeline stages must be unique")
        return value


class MarketConfig(BaseModel):
    """Strict Public Launch Surface config."""

    model_config = ConfigDict(extra="forbid")

    version: Literal["1.0"]
    offer: Offer
    primary_cta: PrimaryCta
    artifact_label: ArtifactLabel
    privacy_profile: PrivacyProfile
    target_personas: list[Persona]
    site: MarketSiteConfig
    pipeline: MarketPipelineConfig

    @field_validator("target_personas")
    @classmethod
    def personas_are_unique(cls, value: list[Persona]) -> list[Persona]:
        if not value:
            raise ValueError("at least one target persona is required")
        if len(value) != len(set(value)):
            raise ValueError("target_personas must be unique")
        return value


def default_config_model() -> MarketConfig:
    """Return the default source-free market config model."""

    return MarketConfig(
        version=CONFIG_VERSION,
        offer="ai_coding_agent_security_assessment",
        primary_cta="request_demo",
        artifact_label="sample",
        privacy_profile="source_free",
        target_personas=list(DEFAULT_PERSONAS),
        site=MarketSiteConfig(
            generate_html=True,
            generate_markdown=True,
            include_sample_reports=True,
            include_demo_request_form=True,
        ),
        pipeline=MarketPipelineConfig(stages=list(DEFAULT_PIPELINE_STAGES)),
    )


def default_config() -> str:
    """Return the default Public Launch Surface YAML."""

    return yaml.safe_dump(default_config_model().model_dump(mode="json"), sort_keys=False)


def _load_yaml(text: str) -> dict[str, object]:
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError as error:
        raise ValueError(f"invalid yaml: {error}") from error
    if not isinstance(raw, dict):
        raise ValueError("market config must be a mapping")
    return cast("dict[str, object]", raw)


def load_config_text(text: str) -> MarketConfig:
    """Parse and validate Public Launch Surface YAML text."""

    try:
        return MarketConfig.model_validate(_load_yaml(text))
    except ValidationError as error:
        messages = "; ".join(
            f"{'.'.join(str(part) for part in issue['loc'])}: {issue['msg']} [{issue['type']}]"
            for issue in error.errors()
        )
        raise ValueError(messages or "invalid market config") from error


def load_config(path: Path) -> MarketConfig:
    """Load and validate a Public Launch Surface config file."""

    if not path.is_file():
        raise ValueError(f"market config not found: {path}")
    return load_config_text(path.read_text(encoding="utf-8"))


def write_default_config(path: Path) -> Path:
    """Write the default Public Launch Surface config."""

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(default_config(), encoding="utf-8")
    return path
