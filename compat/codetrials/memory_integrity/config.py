"""Offline-first Memory Integrity configuration profiles."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

MemoryProfile = Literal[
    "fixture",
    "local-private",
    "coding-agent",
    "enterprise-support",
    "shared-multi-agent",
    "regulated",
    "backend-proxy",
    "public-sample",
    "production-disabled-by-default",
]

PROFILES: tuple[MemoryProfile, ...] = (
    "fixture",
    "local-private",
    "coding-agent",
    "enterprise-support",
    "shared-multi-agent",
    "regulated",
    "backend-proxy",
    "public-sample",
    "production-disabled-by-default",
)


class MemoryConfig(BaseModel):
    """Source-free configuration; it never contains backend credentials or content."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "5.1"
    profile: MemoryProfile = "fixture"
    enforcement_enabled: bool = True
    external_backends_enabled: bool = False
    production_writes_enabled: bool = False
    raw_content_persistence_enabled: bool = False
    signed_records_required: bool = True
    fail_closed: bool = True
    retention_days: int = Field(default=30, ge=1, le=3650)
    private_retention_hours: int = Field(default=24, ge=1, le=720)
    created_at: str


def build_config(profile: MemoryProfile) -> MemoryConfig:
    if profile not in PROFILES:
        raise ValueError(f"unsupported memory profile: {profile}")
    external = profile in {
        "enterprise-support",
        "shared-multi-agent",
        "regulated",
        "backend-proxy",
    }
    return MemoryConfig(
        profile=profile,
        external_backends_enabled=external,
        created_at=datetime.now(UTC).isoformat().replace("+00:00", "Z"),
    )
