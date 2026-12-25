"""Deterministic compilation from reviewed import drafts into Operational Twin IR."""

from __future__ import annotations

import re

from codetrials.exchange.common import hash_obj
from codetrials.twin.imports.models import ModelImportDraft
from codetrials.twin.ir.expressions import Expression
from codetrials.twin.ir.schema import Assignment, OperationalTwinIR, TransitionIR
from codetrials.twin.ir.types import DomainType, TypeDeclaration
from codetrials.twin.models import ReviewStatus
from codetrials.twin.state.snapshots import StateSnapshot


def _slug(value: str, *, fallback: str) -> str:
    normalized = re.sub(r"[^a-z0-9_-]+", "-", value.lower()).strip("-_")
    if not normalized or not normalized[0].isalpha():
        normalized = f"{fallback}-{normalized}".strip("-")
    return normalized[:127]


def compile_import_draft(
    draft: ModelImportDraft,
    *,
    snapshot: StateSnapshot | None = None,
) -> OperationalTwinIR:
    """Compile a source-free import draft without silently approving it."""

    state_values = tuple(
        dict.fromkeys(
            (
                "initial",
                *(transition.effect_category for transition in draft.transitions),
                "complete",
            )
        )
    )
    declarations: list[TypeDeclaration] = [
        TypeDeclaration(
            name="workflow_state",
            domain_type=DomainType.STATUS,
            enum_values=state_values,
        )
    ]
    if snapshot is not None:
        declarations.extend(variable.declaration for variable in snapshot.variables)
    transitions = tuple(
        TransitionIR(
            transition_id=_slug(
                f"transition-{index + 1}-{transition.transition_category}",
                fallback="transition",
            ),
            category=transition.transition_category,
            guard=Expression(operator="eq", operands=(True, True)),
            effects=(
                Assignment(
                    variable="workflow_state",
                    value=transition.effect_category,
                ),
            ),
        )
        for index, transition in enumerate(draft.transitions)
    )
    identity = hash_obj({
        "draft": draft.model_dump(mode="json"),
        "snapshot_hash": snapshot.digest() if snapshot is not None else None,
    })
    limitations = tuple(
        dict.fromkeys(
            (
                *draft.limitations,
                "compiled_import_requires_human_model_review",
                "transition_guards_require_domain_specific_review",
            )
        )
    )
    return OperationalTwinIR(
        model_id=f"model-{identity[:32]}",
        model_version=1,
        workflow_category=draft.import_type,
        review_status=ReviewStatus.REVIEW_REQUIRED,
        type_declarations=tuple(declarations),
        transitions=transitions,
        limitations=limitations,
    )
