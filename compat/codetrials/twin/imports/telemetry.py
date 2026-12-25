"""Trace-derived transition suggestions that never redefine approved models."""

from __future__ import annotations

from codetrials.twin.imports.common import artifact_hash
from codetrials.twin.imports.models import DraftTransition, ModelImportDraft


def import_trace_projection(events: list[dict[str, object]]) -> ModelImportDraft:
    categories = sorted({
        str(event.get("transition_category", "unknown"))
        for event in events
        if event.get("transition_category")
    })
    transitions = tuple(
        DraftTransition(
            transition_category=f"observed_transition_{index}",
            participant_category=str(
                next(
                    (
                        event.get("participant_category", "unknown")
                        for event in events
                        if event.get("transition_category") == category
                    ),
                    "unknown",
                )
            ),
            resource_category="observed_resource_category",
            effect_category=category,
            limitation_categories=("observed_not_proven", "review_required"),
        )
        for index, category in enumerate(categories)
    )
    return ModelImportDraft(
        import_type="telemetry",
        artifact_hash=artifact_hash(events),
        participant_categories=tuple(
            sorted({item.participant_category for item in transitions})
        ),
        resource_categories=("observed_resource_category",) if transitions else (),
        transitions=transitions,
        limitations=(
            "observations_cannot_silently_change_approved_model",
            "requires_human_review",
        ),
    )
