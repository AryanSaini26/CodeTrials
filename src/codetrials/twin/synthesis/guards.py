"""Deterministic review-required guardrail suggestions."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import make_id
from codetrials.twin.counterexamples.schema import CounterexampleRecord


class GuardKind(StrEnum):
    ADD_PRECONDITION = "add_precondition"
    ADD_RESERVATION = "add_reservation"
    ADD_LEASE = "add_lease"
    ADD_FENCING_TOKEN = "add_fencing_token"
    SERIALIZE_STEPS = "serialize_two_steps"
    ADD_APPROVAL_BOUNDARY = "add_approval_boundary"
    NARROW_AUTHORITY = "narrow_authority"
    REDUCE_RETRY_COUNT = "reduce_retry_count"
    ADD_RECONCILIATION = "add_reconciliation"
    ADD_COMPENSATION = "add_compensation"
    MOVE_IRREVERSIBLE_LATER = "move_irreversible_step_later"
    BLOCK_PARTICIPANT_COMBINATION = "block_participant_combination"


class GuardSuggestion(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    suggestion_id: str
    kind: GuardKind
    target_transition_ids: tuple[str, ...]
    participant_categories: tuple[str, ...]
    violated_property_id: str
    rationale: str
    review_status: str = "review_required"


class GuardSuggestionSet(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "1"
    counterexample_property_id: str
    suggestions: tuple[GuardSuggestion, ...]
    automatically_applicable: bool = False
    limitations: tuple[str, ...] = (
        "suggestions require authorized human review",
        "synthesis does not prove property preservation",
    )


def build_guard_suggestion(
    record: CounterexampleRecord,
    kind: GuardKind,
    rationale: str,
    targets: tuple[str, ...],
) -> GuardSuggestion:
    seed = [record.violated_property_id, kind.value, *targets]
    return GuardSuggestion(
        suggestion_id=make_id("twin-guard", seed),
        kind=kind,
        target_transition_ids=targets,
        participant_categories=record.participant_categories,
        violated_property_id=record.violated_property_id,
        rationale=rationale,
    )


def suggest_guards(record: CounterexampleRecord) -> GuardSuggestionSet:
    targets = tuple(step.transition_id for step in record.steps[-2:])
    kinds: list[tuple[GuardKind, str]] = [
        (
            GuardKind.ADD_PRECONDITION,
            "Require the violated property condition before the trigger transition.",
        )
    ]
    if len(record.participant_categories) > 1:
        kinds.extend([
            (
                GuardKind.SERIALIZE_STEPS,
                "Serialize the final conflicting transition categories.",
            ),
            (
                GuardKind.BLOCK_PARTICIPANT_COMBINATION,
                "Disallow this participant-category combination for the operation.",
            ),
        ])
    if record.resource_state_categories:
        kinds.extend([
            (
                GuardKind.ADD_RESERVATION,
                "Reserve affected resource categories before side effects.",
            ),
            (
                GuardKind.ADD_FENCING_TOKEN,
                "Reject stale holders with a monotonic fencing token.",
            ),
        ])
    if any(step.fault_category for step in record.steps):
        kinds.extend([
            (
                GuardKind.ADD_RECONCILIATION,
                "Reconcile uncertain effects before retry or continuation.",
            ),
            (
                GuardKind.REDUCE_RETRY_COUNT,
                "Reduce retry exposure along the fault-bearing path.",
            ),
        ])
    property_key = record.violated_property_id.lower()
    if "authority" in property_key or "approval" in property_key:
        kinds.extend([
            (
                GuardKind.NARROW_AUTHORITY,
                "Narrow participant authority to the modeled operation.",
            ),
            (
                GuardKind.ADD_APPROVAL_BOUNDARY,
                "Require approval before the authority-sensitive transition.",
            ),
        ])
    suggestions = tuple(
        build_guard_suggestion(record, kind, rationale, targets)
        for kind, rationale in kinds
    )
    return GuardSuggestionSet(
        counterexample_property_id=record.violated_property_id,
        suggestions=suggestions,
    )
