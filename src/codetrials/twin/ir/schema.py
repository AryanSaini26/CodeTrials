"""Operational Twin IR v1."""

from __future__ import annotations

import hashlib
import json
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from codetrials.twin.ir.expressions import Expression, referenced_variables
from codetrials.twin.ir.types import TypeDeclaration
from codetrials.twin.models import ReviewStatus


class Assignment(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    variable: str
    value: str | int | bool


class TransitionIR(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    transition_id: str = Field(pattern=r"^[a-z][a-z0-9_-]{0,127}$")
    category: str
    guard: Expression
    effects: tuple[Assignment, ...] = Field(min_length=1)
    nondeterministic_group: str | None = None


class OperationalTwinIR(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["5.0"] = "5.0"
    ir_version: Literal["1"] = "1"
    model_id: str = Field(pattern=r"^model-[a-f0-9]{16,64}$")
    model_version: int = Field(ge=1)
    workflow_category: str
    review_status: ReviewStatus = ReviewStatus.DRAFT
    type_declarations: tuple[TypeDeclaration, ...] = Field(min_length=1)
    transitions: tuple[TransitionIR, ...] = ()
    limitations: tuple[str, ...] = ()

    def canonical_bytes(self) -> bytes:
        payload = self.model_dump(mode="json")
        return json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()

    def digest(self) -> str:
        return hashlib.sha256(self.canonical_bytes()).hexdigest()


def validate_ir(model: OperationalTwinIR) -> tuple[str, ...]:
    errors: list[str] = []
    names = [item.name for item in model.type_declarations]
    if len(names) != len(set(names)):
        errors.append("duplicate_type_declaration")
    transition_ids = [item.transition_id for item in model.transitions]
    if len(transition_ids) != len(set(transition_ids)):
        errors.append("duplicate_transition")
    known = set(names)
    for transition in model.transitions:
        unknown_guard = set(referenced_variables(transition.guard)) - known
        unknown_effects = {item.variable for item in transition.effects} - known
        if unknown_guard:
            errors.append(f"{transition.transition_id}:unknown_guard_variable")
        if unknown_effects:
            errors.append(f"{transition.transition_id}:unknown_effect_variable")
        effect_names = [item.variable for item in transition.effects]
        if len(effect_names) != len(set(effect_names)):
            errors.append(f"{transition.transition_id}:duplicate_effect")
    return tuple(errors)
