"""Stable reason-code registry for v5.0 verification."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TwinReason:
    code: str
    category: str
    summary: str


REASONS: tuple[TwinReason, ...] = (
    TwinReason("TWIN_MODEL_INVALID", "model", "The Operational Twin model is invalid."),
    TwinReason("TWIN_TYPE_MISMATCH", "type", "An expression or value has an invalid type."),
    TwinReason("TWIN_DOMAIN_UNBOUNDED", "bound", "A formal state domain is not finite or bounded."),
    TwinReason("TWIN_TRANSITION_MALFORMED", "transition", "A transition contract is malformed."),
    TwinReason("TWIN_PROPERTY_MALFORMED", "property", "A property specification is malformed."),
    TwinReason("TWIN_ASSUMPTION_MISSING", "assumption", "A required assumption was not declared."),
    TwinReason("TWIN_STATE_SPACE_TOO_LARGE", "bound", "Estimated state space exceeds policy."),
    TwinReason(
        "TWIN_COUNTEREXAMPLE_FOUND", "verification", "A reviewed property has a counterexample."
    ),
    TwinReason("TWIN_VERIFICATION_TIMEOUT", "backend", "Verification exceeded its time limit."),
    TwinReason("TWIN_BACKEND_UNAVAILABLE", "backend", "The requested backend is unavailable."),
    TwinReason(
        "TWIN_BACKEND_DISAGREEMENT",
        "backend",
        "Verification backends disagree; review is required.",
    ),
    TwinReason("TWIN_MODEL_STALE", "lifecycle", "A material model binding changed."),
    TwinReason(
        "TWIN_TRACE_DIVERGENCE",
        "conformance",
        "Observed behavior diverged from the model.",
    ),
    TwinReason(
        "TWIN_ENVIRONMENT_OUTSIDE_MODEL",
        "environment",
        "The observed environment is outside the reviewed model.",
    ),
    TwinReason(
        "TWIN_GENERATED_MODEL_NOT_REVIEWED",
        "review",
        "A generated model or property requires explicit human review.",
    ),
)


def all_reason_codes() -> tuple[str, ...]:
    return tuple(item.code for item in REASONS)


def reason_registry() -> tuple[dict[str, str], ...]:
    return tuple(
        {"code": item.code, "category": item.category, "summary": item.summary}
        for item in REASONS
    )
