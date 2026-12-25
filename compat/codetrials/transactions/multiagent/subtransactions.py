"""Bounded sub-transaction models."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class SubTransaction(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    sub_transaction_id: str
    parent_transaction_id: str
    delegation_id: str
    plan_hash: str
    dependency_ids: list[str] = Field(default_factory=list)
    resource_hashes: list[str]
    expected_final_state: str


class SubTransactionResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    sub_transaction_id: str
    status: Literal[
        "passed",
        "failed",
        "compensated",
        "unknown",
        "manual_recovery_required",
    ]
    final_state_category: str
    receipt_hash: str
    compensation_receipt_hashes: list[str] = Field(default_factory=list)

