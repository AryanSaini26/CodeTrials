"""Offline-first v4.9 transaction configuration profiles."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.transactions.models import TransactionProfile, utc_now

PROFILES: tuple[TransactionProfile, ...] = (
    "fixture",
    "local-native",
    "temporal",
    "restate",
    "dbos",
    "enterprise-gateway",
    "multi-agent",
    "public-sample",
    "production-disabled-by-default",
)


class TransactionConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "4.9"
    profile: TransactionProfile = "fixture"
    durable_backend: str = "native"
    external_mutations_enabled: bool = False
    live_participants_enabled: bool = False
    irreversible_fixture_actions_simulated: bool = True
    source_free_public_artifacts: bool = True
    created_at: str


def build_config(profile: TransactionProfile) -> TransactionConfig:
    if profile not in PROFILES:
        raise ValueError(f"unsupported transaction profile: {profile}")
    backend = profile if profile in {"temporal", "restate", "dbos"} else "native"
    return TransactionConfig(profile=profile, durable_backend=backend, created_at=utc_now())
