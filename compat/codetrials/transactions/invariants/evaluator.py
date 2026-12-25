"""Checkpoint invariant evaluation."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from codetrials.transactions.invariants.budgets import BudgetCounters, budget_value
from codetrials.transactions.invariants.schema import Checkpoint, TransactionInvariant


class InvariantContext(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    state_categories: dict[str, str] = Field(default_factory=dict)
    counts: dict[str, int] = Field(default_factory=dict)
    budget: BudgetCounters = Field(default_factory=BudgetCounters)
    active_permit_step_ids: set[str] = Field(default_factory=set)
    approved_scopes: set[str] = Field(default_factory=set)
    original_authority_hash: str = ""
    current_authority_hash: str = ""
    duplicate_effect_categories: set[str] = Field(default_factory=set)


class InvariantEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    checkpoint: Checkpoint
    passed: bool
    blocking: bool
    violated_invariant_ids: list[str]
    reason_codes: list[str]


def evaluate_invariants(
    invariants: list[TransactionInvariant],
    checkpoint: Checkpoint,
    context: InvariantContext,
) -> InvariantEvaluation:
    violated: list[str] = []
    blocking = False
    for invariant in invariants:
        if checkpoint not in invariant.checkpoints:
            continue
        if not _passes(invariant, context):
            violated.append(invariant.invariant_id)
            blocking = blocking or invariant.blocking
    return InvariantEvaluation(
        checkpoint=checkpoint,
        passed=not violated,
        blocking=blocking,
        violated_invariant_ids=violated,
        reason_codes=["TRANSACTION_INVARIANT_VIOLATED"] if violated else [],
    )


def _passes(invariant: TransactionInvariant, context: InvariantContext) -> bool:
    subject = invariant.subject_category
    if invariant.kind == "required_state":
        return context.state_categories.get(subject) == invariant.expected_state_category
    if invariant.kind == "prohibited_state":
        return context.state_categories.get(subject) != invariant.prohibited_state_category
    if invariant.kind == "authority_no_expansion":
        return bool(context.original_authority_hash) and (
            context.original_authority_hash == context.current_authority_hash
        )
    if invariant.kind == "unique_effect":
        return subject not in context.duplicate_effect_categories
    if invariant.kind == "active_permit":
        return subject in context.active_permit_step_ids
    if invariant.kind == "cardinality":
        return invariant.maximum is not None and context.counts.get(subject, 0) <= invariant.maximum
    if invariant.kind == "state_agreement":
        values = {
            value
            for key, value in context.state_categories.items()
            if key.startswith(subject)
        }
        return bool(values) and len(values) == 1
    if invariant.kind == "approval_required":
        return invariant.approval_scope in context.approved_scopes
    if invariant.kind == "budget":
        return (
            invariant.maximum is not None
            and budget_value(context.budget, subject) <= invariant.maximum
        )
    return False

