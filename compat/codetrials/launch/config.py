"""Source-free Launch Kit configuration.

The Launch Kit config is intentionally small and strict. It describes the public-facing offer,
pricing posture, buyer personas, and privacy profile used by later assessment/proposal/outreach
generators without embedding customer, repository, prompt, log, diff, or source-code details.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal, cast

import yaml
from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

CONFIG_VERSION = "1.0"

Offer = Literal["ai_coding_agent_security_assessment"]
PrivacyProfile = Literal["source_free", "strict"]
Persona = Literal[
    "appsec",
    "platform_lead",
    "dev_productivity",
    "ai_governance",
    "security_manager",
    "startup_cto",
]
PriceBand = Literal["free", "free_to_2k", "2k_to_5k", "5k_to_15k"]

DEFAULT_PERSONAS: tuple[Persona, ...] = (
    "appsec",
    "platform_lead",
    "dev_productivity",
    "ai_governance",
    "security_manager",
    "startup_cto",
)


class LaunchPricing(BaseModel):
    model_config = ConfigDict(extra="forbid")

    feedback_call: PriceBand
    design_partner: PriceBand
    early_paid_assessment: PriceBand
    serious_paid_pilot: PriceBand


class LaunchConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: Literal["1.0"]
    offer: Offer
    default_profile: str
    artifact_label: str
    privacy_profile: PrivacyProfile
    pricing: LaunchPricing
    personas: list[Persona]

    @field_validator("default_profile", "artifact_label")
    @classmethod
    def text_fields_are_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("launch config text fields must not be blank")
        return value

    @field_validator("artifact_label")
    @classmethod
    def artifact_label_is_public_safe(cls, value: str) -> str:
        allowed = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-")
        if any(character not in allowed for character in value):
            raise ValueError(
                "artifact_label must use only letters, numbers, underscores, or dashes"
            )
        return value

    @field_validator("personas")
    @classmethod
    def personas_are_unique(cls, value: list[Persona]) -> list[Persona]:
        if not value:
            raise ValueError("at least one persona is required")
        if len(value) != len(set(value)):
            raise ValueError("personas must be unique")
        return value


def default_config_model() -> LaunchConfig:
    return LaunchConfig(
        version=CONFIG_VERSION,
        offer="ai_coding_agent_security_assessment",
        default_profile="github-mcp-ci",
        artifact_label="local_demo",
        privacy_profile="source_free",
        pricing=LaunchPricing(
            feedback_call="free",
            design_partner="free_to_2k",
            early_paid_assessment="2k_to_5k",
            serious_paid_pilot="5k_to_15k",
        ),
        personas=list(DEFAULT_PERSONAS),
    )


def default_config() -> str:
    """Return the default Launch Kit YAML."""
    payload = default_config_model().model_dump(mode="json")
    return yaml.safe_dump(payload, sort_keys=False)


def _load_yaml(text: str) -> dict[str, object]:
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError as error:
        raise ValueError(f"invalid yaml: {error}") from error
    if not isinstance(raw, dict):
        raise ValueError("launch config must be a mapping")
    return cast("dict[str, object]", raw)


def load_config_text(text: str) -> LaunchConfig:
    """Parse and validate Launch Kit YAML text."""
    try:
        return LaunchConfig.model_validate(_load_yaml(text))
    except ValidationError as error:
        messages = "; ".join(
            f"{'.'.join(str(part) for part in issue['loc'])}: {issue['msg']} [{issue['type']}]"
            for issue in error.errors()
        )
        raise ValueError(messages or "invalid launch config") from error


def load_config(path: Path) -> LaunchConfig:
    if not path.is_file():
        raise ValueError(f"launch config not found: {path}")
    return load_config_text(path.read_text(encoding="utf-8"))


def write_default_config(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(default_config(), encoding="utf-8")
    return path
