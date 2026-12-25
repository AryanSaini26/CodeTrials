"""Backend-neutral property compilation."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.twin.properties.schema import PropertyBundle
from codetrials.twin.properties.validation import validate_property_bundle


class CompiledProperty(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    property_id: str
    category: str
    predicate_operator: str
    predicate_operands: tuple[str | int | bool, ...]
    bound: int | None
    assumption_ids: tuple[str, ...]


def compile_properties(bundle: PropertyBundle) -> tuple[CompiledProperty, ...]:
    errors = validate_property_bundle(bundle)
    if errors:
        raise ValueError("; ".join(errors))
    return tuple(
        CompiledProperty(
            property_id=item.property_id,
            category=item.category.value,
            predicate_operator=item.predicate.operator,
            predicate_operands=item.predicate.operands,
            bound=item.bound,
            assumption_ids=item.assumption_ids,
        )
        for item in bundle.properties
    )
