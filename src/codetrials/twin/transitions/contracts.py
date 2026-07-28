"""Transition Contract v1 and v4.9 Side-Effect Contract projection."""

from __future__ import annotations

import hashlib
import json
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from codetrials.transactions.effects.schema import SideEffectContract
from codetrials.transactions.participants import ParticipantCapabilityManifest
from codetrials.twin.ir.expressions import Expression
from codetrials.twin.ir.schema import Assignment


class TransitionOutcome(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    outcome_category: str
    effects: tuple[Assignment, ...] = ()
    terminal: bool = False


class CompensationRelation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    supported: bool
    compensation_category: str | None = None
    limitations: tuple[str, ...] = ()


class TransitionContract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1"] = "1"
    transition_id: str = Field(pattern=r"^transition-[a-f0-9]{16,64}$")
    participant_id: str = Field(pattern=r"^participant-[a-f0-9]{16,64}$")
    source_state_predicate: Expression
    action_category: str
    authority_requirement: str
    preconditions: tuple[Expression, ...] = ()
    resource_reads: tuple[str, ...] = ()
    resource_writes: tuple[str, ...] = ()
    possible_outcomes: tuple[TransitionOutcome, ...] = Field(min_length=1)
    failure_outcomes: tuple[TransitionOutcome, ...] = Field(min_length=1)
    compensation_relation: CompensationRelation
    timing_category: str
    observability: Literal["fully_observed", "partially_observed", "receipt_only", "unknown"]
    limitations: tuple[str, ...] = ()
    unmodeled_outcomes: tuple[str, ...] = ()
    origin_contract_hash: str | None = None

    @model_validator(mode="after")
    def coherent(self) -> TransitionContract:
        categories = [
            item.outcome_category for item in self.possible_outcomes + self.failure_outcomes
        ]
        if len(categories) != len(set(categories)):
            raise ValueError("transition outcome categories must be unique")
        if set(self.resource_reads) & set(self.resource_writes):
            # Read-modify-write is valid and explicit; duplicates within each side are not.
            pass
        if len(set(self.resource_reads)) != len(self.resource_reads):
            raise ValueError("duplicate resource read")
        if len(set(self.resource_writes)) != len(self.resource_writes):
            raise ValueError("duplicate resource write")
        return self

    @property
    def nondeterministic(self) -> bool:
        return len(self.possible_outcomes) + len(self.failure_outcomes) > 1

    def digest(self) -> str:
        payload = self.model_dump(mode="json")
        return hashlib.sha256(
            json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
        ).hexdigest()


def import_effect_contract(
    contract: SideEffectContract,
    *,
    manifest: ParticipantCapabilityManifest,
) -> TransitionContract:
    manifest_hash = manifest.manifest_hash()
    participant_id = f"participant-{manifest_hash[:32]}"
    seed = {
        "manifest_hash": manifest_hash,
        "contract": contract.model_dump(mode="json"),
    }
    digest = hashlib.sha256(
        json.dumps(seed, separators=(",", ":"), sort_keys=True).encode()
    ).hexdigest()
    resource = f"resource-category:{contract.resource_class}"
    success_effects = (
        ()
        if contract.effect_class in {"read_only", "pure_computation"}
        else (Assignment(variable="transaction_state", value="effect_recorded"),)
    )
    failures = [
        TransitionOutcome(outcome_category="failed_before_effect"),
        TransitionOutcome(outcome_category="timeout_before_effect"),
    ]
    unmodeled: list[str] = []
    if contract.reconciliation_support:
        failures.append(TransitionOutcome(outcome_category="outcome_unknown"))
    else:
        unmodeled.append("outcome_after_lost_response")
    return TransitionContract(
        transition_id=f"transition-{digest[:32]}",
        participant_id=participant_id,
        source_state_predicate=Expression(operator="eq", operands=(True, True)),
        action_category=contract.operation_category,
        authority_requirement=(
            "scoped_human_approval" if contract.required_approval else "scoped_authority"
        ),
        preconditions=tuple(
            Expression(operator="eq", operands=(f"${item}", True))
            for item in sorted(set(contract.precondition_support))
        ),
        resource_reads=(resource,),
        resource_writes=(
            () if contract.effect_class in {"read_only", "pure_computation"} else (resource,)
        ),
        possible_outcomes=(
            TransitionOutcome(
                outcome_category="completed",
                effects=success_effects,
                terminal=contract.irreversible,
            ),
        ),
        failure_outcomes=tuple(failures),
        compensation_relation=CompensationRelation(
            supported=contract.compensation_support,
            compensation_category=(
                f"compensate:{contract.operation_category}"
                if contract.compensation_support
                else None
            ),
            limitations=("irreversible",) if contract.irreversible else (),
        ),
        timing_category="bounded_external_operation",
        observability="fully_observed" if contract.reconciliation_support else "receipt_only",
        limitations=tuple(sorted(set(contract.limitations))),
        unmodeled_outcomes=tuple(unmodeled),
        origin_contract_hash=hashlib.sha256(
            json.dumps(
                contract.model_dump(mode="json"), separators=(",", ":"), sort_keys=True
            ).encode()
        ).hexdigest(),
    )
