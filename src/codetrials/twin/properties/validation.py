"""Deterministic property/assumption validation."""

from __future__ import annotations

from codetrials.twin.properties.schema import PropertyBundle


def validate_property_bundle(bundle: PropertyBundle) -> tuple[str, ...]:
    errors: list[str] = []
    identifiers = [item.property_id for item in bundle.properties]
    if len(identifiers) != len(set(identifiers)):
        errors.append("duplicate_property_id")
    assumption_ids = [item.assumption_id for item in bundle.assumptions]
    if len(assumption_ids) != len(set(assumption_ids)):
        errors.append("duplicate_assumption_id")
    known = set(assumption_ids)
    for item in bundle.properties:
        if not set(item.assumption_ids) <= known:
            errors.append(f"{item.property_id}:missing_assumption")
    return tuple(errors)
