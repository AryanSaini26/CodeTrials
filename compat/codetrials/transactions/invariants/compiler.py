"""Deterministic compiler for declarative invariant policy."""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from codetrials.transactions.invariants.schema import (
    Checkpoint,
    InvariantKind,
    TransactionInvariant,
)

_KINDS: set[str] = {
    "required_state",
    "prohibited_state",
    "authority_no_expansion",
    "unique_effect",
    "active_permit",
    "cardinality",
    "state_agreement",
    "approval_required",
    "budget",
}
_CHECKPOINTS: set[str] = {
    "before_prepare",
    "before_commit",
    "after_commit",
    "before_finalization",
    "after_compensation",
}


def compile_invariants(
    rules: Iterable[Mapping[str, object]],
) -> list[TransactionInvariant]:
    """Compile approved rules without adding scopes, capabilities, or conditions."""
    compiled: list[TransactionInvariant] = []
    seen: set[str] = set()
    for raw in rules:
        invariant_id = str(raw.get("invariant_id", "")).strip()
        kind = str(raw.get("kind", "")).strip()
        checkpoints = [str(value) for value in raw.get("checkpoints", [])]  # type: ignore[arg-type]
        if not invariant_id or invariant_id in seen:
            raise ValueError("invariant ids must be non-empty and unique")
        if kind not in _KINDS:
            raise ValueError(f"unsupported invariant kind: {kind}")
        if not checkpoints or any(value not in _CHECKPOINTS for value in checkpoints):
            raise ValueError("invariants require supported checkpoints")
        maximum = raw.get("maximum")
        compiled.append(
            TransactionInvariant(
                invariant_id=invariant_id,
                kind=kind,  # type: ignore[arg-type]
                description_category=str(raw.get("description_category", kind)),
                checkpoints=checkpoints,  # type: ignore[arg-type]
                subject_category=str(raw.get("subject_category", "")),
                expected_state_category=str(raw.get("expected_state_category", "")),
                prohibited_state_category=str(raw.get("prohibited_state_category", "")),
                maximum=None if maximum is None else int(str(maximum)),
                approval_scope=str(raw.get("approval_scope", "")),
                blocking=bool(raw.get("blocking", True)),
            )
        )
        seen.add(invariant_id)
    return compiled


def supported_kinds() -> tuple[InvariantKind, ...]:
    return tuple(sorted(_KINDS))  # type: ignore[return-value]


def supported_checkpoints() -> tuple[Checkpoint, ...]:
    return tuple(sorted(_CHECKPOINTS))  # type: ignore[return-value]

