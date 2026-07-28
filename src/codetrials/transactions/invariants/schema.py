"""Transaction Invariant v1 schema."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

InvariantKind = Literal[
    "required_state",
    "prohibited_state",
    "authority_no_expansion",
    "unique_effect",
    "active_permit",
    "cardinality",
    "state_agreement",
    "approval_required",
    "budget",
]

Checkpoint = Literal[
    "before_prepare",
    "before_commit",
    "after_commit",
    "before_finalization",
    "after_compensation",
]


class TransactionInvariant(BaseModel):
    """Source-free invariant evaluated at named transaction checkpoints."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1"] = "1"
    invariant_id: str
    kind: InvariantKind
    description_category: str
    checkpoints: list[Checkpoint]
    subject_category: str
    expected_state_category: str = ""
    prohibited_state_category: str = ""
    maximum: int | None = Field(default=None, ge=0)
    approval_scope: str = ""
    blocking: bool = True

