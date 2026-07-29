"""Scenario v1 and environment-response models."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from codetrials.twin.exploration.state_hash import ExplorerState
from codetrials.twin.faults.schema import Fault


class EnvironmentResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    trigger_category: str
    response_transition_id: str
    delay_steps: int = Field(default=0, ge=0)
    nondeterministic: bool = False


class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1"] = "1"
    scenario_id: str
    scenario_category: str
    initial_state: ExplorerState
    scheduled_transition_ids: tuple[str, ...] = ()
    faults: tuple[Fault, ...] = ()
    environment_responses: tuple[EnvironmentResponse, ...] = ()
    max_steps: int = Field(default=100, ge=1)
    seed: int = 0
    review_status: Literal["review_required", "reviewed"] = "review_required"
    origin: Literal["fixture", "synthetic", "ontology_draft", "policy_draft"] = "fixture"
    limitations: tuple[str, ...] = ()


class TransitionProbability(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    transition_id: str
    probability: float = Field(gt=0.0, le=1.0)
