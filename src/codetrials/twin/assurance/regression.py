"""Exact verification-regression triggers."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class RegressionBindings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    transaction_plan_hash: str
    participant_contract_hashes: tuple[str, ...]
    property_hashes: tuple[str, ...]
    policy_hash: str
    model_hash: str
    runtime_evidence_hashes: tuple[str, ...]


class RegressionCheck(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    rerun_required: bool
    changed_categories: tuple[str, ...]
    reason_codes: tuple[str, ...]


def check_verification_regression(
    previous: RegressionBindings,
    current: RegressionBindings,
) -> RegressionCheck:
    comparisons = (
        ("transaction_plan", previous.transaction_plan_hash, current.transaction_plan_hash),
        (
            "participant_contract",
            tuple(sorted(previous.participant_contract_hashes)),
            tuple(sorted(current.participant_contract_hashes)),
        ),
        (
            "property",
            tuple(sorted(previous.property_hashes)),
            tuple(sorted(current.property_hashes)),
        ),
        ("policy", previous.policy_hash, current.policy_hash),
        ("model", previous.model_hash, current.model_hash),
        (
            "runtime_evidence",
            tuple(sorted(previous.runtime_evidence_hashes)),
            tuple(sorted(current.runtime_evidence_hashes)),
        ),
    )
    changed = tuple(
        category for category, old, new in comparisons if old != new
    )
    return RegressionCheck(
        rerun_required=bool(changed),
        changed_categories=changed,
        reason_codes=(
            ("TWIN_VERIFICATION_REGRESSION_RERUN_REQUIRED",)
            if changed
            else ("TWIN_VERIFICATION_BINDINGS_UNCHANGED",)
        ),
    )
