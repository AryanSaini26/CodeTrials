"""Contained transaction pilot appliance definition."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class PilotComponent(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    component: str
    mode: str
    external_mutation_enabled: bool = False


def transaction_pilot_appliance() -> dict[str, object]:
    names = (
        ("agent", "fixture"),
        ("coordinator", "native_local"),
        ("durable_backend", "native_local"),
        ("mcp_participant", "fixture_extension"),
        ("http_participant", "dry_run"),
        ("github_participant", "fixture_preview"),
        ("ci_participant", "fixture"),
        ("approval_service", "fixture_signed"),
        ("receipt_verifier", "offline"),
        ("failure_injector", "deterministic"),
    )
    components = [PilotComponent(component=name, mode=mode) for name, mode in names]
    return {
        "schema_version": "4.9",
        "appliance": "transaction_pilot",
        "status": "fixture_ready",
        "components": [item.model_dump(mode="json") for item in components],
        "external_mutations": "disabled_by_default",
    }

