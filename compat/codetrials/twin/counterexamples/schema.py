"""Counterexample Record v1."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CounterexampleStep(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    sequence: int = Field(ge=1)
    source_state_hash: str
    transition_id: str
    target_state_hash: str
    participant_category: str
    resource_categories: tuple[str, ...] = ()
    resource_state_changes: tuple[str, ...] = ()
    fault_category: str | None = None


class MinimalityEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: Literal[
        "shortest_by_bfs",
        "locally_minimal_by_replay",
        "metadata_normalized",
        "not_minimized",
    ]
    replay_validated: bool = False
    removed_steps: int = Field(default=0, ge=0)
    removed_participants: int = Field(default=0, ge=0)
    removed_faults: int = Field(default=0, ge=0)
    removed_resource_changes: int = Field(default=0, ge=0)
    removed_assumptions: int = Field(default=0, ge=0)


class CounterexampleRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1"] = "1"
    artifact_type: Literal["counterexample_record"] = "counterexample_record"
    initial_state_hash: str
    final_state_hash: str
    initial_state_category: str = "source_free_snapshot"
    steps: tuple[CounterexampleStep, ...]
    participant_categories: tuple[str, ...]
    resource_state_categories: tuple[str, ...]
    violated_property_id: str
    assumptions: tuple[str, ...] = ()
    bound: int | None = Field(default=None, ge=1)
    backend: str
    minimality: MinimalityEvidence
    limitations: tuple[str, ...]


class CounterexampleComparison(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    same_violation: bool
    shared_transition_ids: tuple[str, ...]
    only_left_transition_ids: tuple[str, ...]
    only_right_transition_ids: tuple[str, ...]
    shared_participant_categories: tuple[str, ...]
    left_step_count: int
    right_step_count: int
    causal_overlap_ratio: float = Field(ge=0.0, le=1.0)
