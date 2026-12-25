"""Participant State Machine v1 and v4.9 capability import."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from codetrials.transactions.participants import ParticipantCapabilityManifest
from codetrials.twin.transitions.contracts import TransitionContract, import_effect_contract


class ParticipantStateTransition(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    transition_id: str
    source_state: str
    target_states: tuple[str, ...] = Field(min_length=1)
    transition_contract_hash: str | None = None
    category: Literal["operation", "failure", "recovery", "environment"]


class ParticipantStateMachine(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1"] = "1"
    participant_id: str = Field(pattern=r"^participant-[a-f0-9]{16,64}$")
    participant_category: str
    manifest_hash: str
    trust_status: Literal[
        "declared_untrusted",
        "fixture_passed",
        "observed_passed",
        "failed",
    ]
    states: tuple[str, ...] = Field(min_length=2)
    initial_state: str
    transitions: tuple[ParticipantStateTransition, ...]
    limitations: tuple[str, ...] = ()

    @model_validator(mode="after")
    def coherent(self) -> ParticipantStateMachine:
        if len(set(self.states)) != len(self.states):
            raise ValueError("participant state names must be unique")
        if self.initial_state not in self.states:
            raise ValueError("initial participant state is not declared")
        known = set(self.states)
        for transition in self.transitions:
            if transition.source_state not in known or not set(transition.target_states) <= known:
                raise ValueError("participant transition references an unknown state")
        return self


def import_participant_manifest(
    manifest: ParticipantCapabilityManifest,
) -> tuple[ParticipantStateMachine, tuple[TransitionContract, ...]]:
    contracts = tuple(
        import_effect_contract(item, manifest=manifest) for item in manifest.operations
    )
    manifest_hash = manifest.manifest_hash()
    participant_id = f"participant-{manifest_hash[:32]}"
    transitions = [
        ParticipantStateTransition(
            transition_id=f"operation-{index}",
            source_state="available",
            target_states=("available", "degraded"),
            transition_contract_hash=contract.digest(),
            category="operation",
        )
        for index, contract in enumerate(contracts)
    ]
    transitions.extend([
        ParticipantStateTransition(
            transition_id="participant-failure",
            source_state="available",
            target_states=("degraded", "unavailable"),
            category="failure",
        ),
        ParticipantStateTransition(
            transition_id="participant-recovery",
            source_state="unavailable",
            target_states=("degraded", "available"),
            category="recovery",
        ),
    ])
    machine = ParticipantStateMachine(
        participant_id=participant_id,
        participant_category=manifest.participant_category,
        manifest_hash=manifest_hash,
        trust_status=manifest.conformance_status,
        states=("available", "degraded", "unavailable"),
        initial_state="available",
        transitions=tuple(transitions),
        limitations=tuple(sorted(set(manifest.limitations))),
    )
    return machine, contracts
