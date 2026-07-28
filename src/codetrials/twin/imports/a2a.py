"""A2A task and capability draft import."""

from __future__ import annotations

from typing import cast

from codetrials.twin.imports.common import anonymous_category, artifact_hash
from codetrials.twin.imports.models import DraftTransition, ModelImportDraft


def import_a2a_card(document: dict[str, object]) -> ModelImportDraft:
    raw_skills = document.get("skills", [])
    if not isinstance(raw_skills, list):
        raise ValueError("A2A skills must be an array")
    skills = cast("list[object]", raw_skills)
    transitions = tuple(
        DraftTransition(
            transition_category=f"a2a_task_{index}",
            participant_category="a2a_agent",
            resource_category=anonymous_category("task-resource", index),
            effect_category="delegated_unknown",
            limitation_categories=(
                "authority_must_be_bound_separately",
                "capability_declaration_untrusted",
            ),
        )
        for index, item in enumerate(skills)
        if isinstance(item, dict)
    )
    return ModelImportDraft(
        import_type="a2a",
        artifact_hash=artifact_hash(document),
        participant_categories=("a2a_agent",),
        resource_categories=tuple(
            sorted({item.resource_category for item in transitions})
        ),
        transitions=transitions,
        limitations=("delegation_requires_v4_9_binding", "requires_human_review"),
    )
