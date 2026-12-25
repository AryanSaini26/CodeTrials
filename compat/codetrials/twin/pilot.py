"""Contained v5.0 Operational Twin pilot appliance."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class TwinPilotComponent(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    component: str
    implementation: str
    external_mutation_enabled: bool = False


def twin_pilot_appliance() -> dict[str, object]:
    components = (
        ("agent", "fixture_agent"),
        ("transaction_coordinator", "v4.9_native"),
        ("twin_model_service", "v5.0_local"),
        ("native_explorer", "explicit_state"),
        ("formal_backend_runner", "isolated_optional"),
        ("participant_fixtures", "source_free"),
        ("fault_injector", "deterministic"),
        ("execution_gate", "fail_closed"),
        ("runtime_trace_collector", "journal_and_receipt_projection"),
        ("verifier", "offline"),
    )
    modeled = tuple(
        TwinPilotComponent(component=name, implementation=implementation)
        for name, implementation in components
    )
    return {
        "schema_version": "5.0",
        "appliance": "operational_twin_pilot",
        "status": "fixture_ready",
        "components": [item.model_dump(mode="json") for item in modeled],
        "external_mutations": "disabled_by_default",
    }
