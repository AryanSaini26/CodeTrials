"""Offline-first Operational Twin configuration profiles."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.twin.models import SCHEMA_VERSION, TwinProfile, utc_now

PROFILES: tuple[TwinProfile, ...] = (
    "fixture",
    "explicit-state",
    "symbolic-bounded",
    "simulation",
    "hybrid",
    "ci",
    "enterprise-gateway",
    "public-sample",
    "production-disabled-by-default",
)


class TwinConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = SCHEMA_VERSION
    profile: TwinProfile = "fixture"
    native_exploration_enabled: bool = True
    external_backends_enabled: bool = False
    external_mutations_enabled: bool = False
    generated_artifacts_require_review: bool = True
    source_free_public_artifacts: bool = True
    default_state_limit: int = 10_000
    default_depth_limit: int = 100
    created_at: str


def build_config(profile: TwinProfile) -> TwinConfig:
    if profile not in PROFILES:
        raise ValueError(f"unsupported twin profile: {profile}")
    external_backends = profile in {"symbolic-bounded", "hybrid", "enterprise-gateway"}
    return TwinConfig(
        profile=profile,
        external_backends_enabled=external_backends,
        created_at=utc_now(),
    )
