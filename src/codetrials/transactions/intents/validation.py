"""Fail-closed Transaction Intent validation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from codetrials.transactions.intents.schema import TransactionIntent


@dataclass(frozen=True, slots=True)
class IntentValidation:
    valid: bool
    errors: tuple[str, ...]
    warnings: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": "4.9",
            "valid": self.valid,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
        }


def validate_intent(intent: TransactionIntent) -> IntentValidation:
    errors: list[str] = []
    warnings: list[str] = []
    if not intent.intent_id.startswith("transaction-intent_"):
        errors.append("intent_id must be content-addressed")
    if not intent.allowed_outcomes:
        errors.append("at least one allowed outcome is required")
    overlap = set(intent.allowed_outcomes) & set(intent.prohibited_outcomes)
    if overlap:
        errors.append("an outcome cannot be both allowed and prohibited")
    resources = set(intent.resource_categories)
    if not resources:
        errors.append("at least one resource category is required")
    if not resources.issubset(set(intent.authority.resource_categories)):
        errors.append("intent resource categories exceed authority")
    if not intent.authority.capability_categories:
        errors.append("authority grants no capability categories")
    if intent.deadline >= intent.authority.expires_at:
        errors.append("authority must remain valid beyond the intent deadline")
    timestamps = (
        ("deadline", intent.deadline),
        ("authority expiry", intent.authority.expires_at),
    )
    for field, value in timestamps:
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                errors.append(f"{field} must be timezone-aware")
        except ValueError:
            errors.append(f"{field} must be ISO-8601")
    if intent.evidence_origin != "observed":
        warnings.append("intent uses non-observed evidence")
    return IntentValidation(not errors, tuple(errors), tuple(warnings))
