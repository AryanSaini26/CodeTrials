"""Deterministic effect classification; no model inference is used."""

from __future__ import annotations

from dataclasses import dataclass

_READS = frozenset({"read", "get", "list", "inspect", "query", "compare"})
_PURE = frozenset({"calculate", "compile", "validate", "render", "hash"})
_IRREVERSIBLE = frozenset({"merge", "publish", "send_external", "delete_permanent"})


@dataclass(frozen=True, slots=True)
class EffectClassification:
    effect_class: str
    confidence: str
    reason_codes: tuple[str, ...]


def classify_effect(
    operation_category: str,
    *,
    mutates: bool,
    idempotency_primitives: tuple[str, ...] = (),
    supports_prepare: bool = False,
    supports_reservation: bool = False,
    supports_compensation: bool = False,
    reversible: bool = False,
    irreversible: bool = False,
) -> EffectClassification:
    operation = operation_category.lower()
    if not mutates and operation in _READS:
        return EffectClassification("read_only", "high", ("TRANSACTION_EFFECT_CLASSIFIED",))
    if not mutates and operation in _PURE:
        return EffectClassification("pure_computation", "high", ("TRANSACTION_EFFECT_CLASSIFIED",))
    if irreversible or operation in _IRREVERSIBLE:
        return EffectClassification("irreversible", "high", ("TRANSACTION_EFFECT_CLASSIFIED",))
    if supports_prepare:
        return EffectClassification("prepare_commit", "high", ("TRANSACTION_EFFECT_CLASSIFIED",))
    if supports_reservation:
        return EffectClassification("reservable", "high", ("TRANSACTION_EFFECT_CLASSIFIED",))
    if reversible:
        return EffectClassification("reversible", "high", ("TRANSACTION_EFFECT_CLASSIFIED",))
    if supports_compensation:
        return EffectClassification("compensable", "high", ("TRANSACTION_EFFECT_CLASSIFIED",))
    if set(idempotency_primitives) & {
        "conditional_write",
        "compare_and_set",
        "resource_version",
    }:
        return EffectClassification(
            "conditionally_idempotent_write",
            "high",
            ("TRANSACTION_EFFECT_CLASSIFIED",),
        )
    if set(idempotency_primitives) & {
        "idempotency_key",
        "deterministic_operation_id",
        "transactional_inbox",
    }:
        return EffectClassification(
            "idempotent_write", "high", ("TRANSACTION_EFFECT_CLASSIFIED",)
        )
    return EffectClassification(
        "unknown", "low", ("TRANSACTION_CAPABILITY_UNSUPPORTED",)
    )
