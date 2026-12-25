"""Reconciliation evidence and outcome categories."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

OutcomeCategory = Literal[
    "definitely_not_applied",
    "definitely_applied",
    "partially_applied",
    "duplicate_prevented",
    "compensated",
    "unknown",
    "participant_unreachable",
    "professional_or_operator_review_required",
]


class ReconciliationEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    transaction_id: str
    step_id: str
    participant_id: str
    fingerprint: str
    reachable: bool
    observed_effect_hash: str = ""
    observed_state_category: str = ""
    duplicate_prevented: bool = False
    compensation_confirmed: bool = False
    partial_indicators: list[str] = Field(default_factory=list)
    evidence_hash: str


class ReconciliationDecision(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    transaction_id: str
    step_id: str
    outcome: OutcomeCategory
    retry_allowed: bool
    finalization_allowed: bool
    evidence_hashes: list[str]
    reason_codes: list[str]

