"""Deterministic repair-plan generation."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

from codetrials.transactions.reconciliation.outcomes import ReconciliationDecision

RepairKind = Literal[
    "record_external_completion",
    "retry_safely",
    "compensate",
    "request_evidence",
    "escalate",
    "mark_manual_resolution",
]


class RepairAction(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    sequence: int
    kind: RepairKind
    step_id: str
    requires_operator: bool
    reason_category: str


def build_repair_plan(decision: ReconciliationDecision) -> list[RepairAction]:
    mapping: dict[str, tuple[RepairKind, bool]] = {
        "definitely_applied": ("record_external_completion", False),
        "definitely_not_applied": ("retry_safely", False),
        "duplicate_prevented": ("record_external_completion", False),
        "compensated": ("record_external_completion", False),
        "partially_applied": ("compensate", True),
        "unknown": ("request_evidence", True),
        "participant_unreachable": ("escalate", True),
        "professional_or_operator_review_required": ("mark_manual_resolution", True),
    }
    kind, operator = mapping[decision.outcome]
    return [
        RepairAction(
            sequence=1,
            kind=kind,
            step_id=decision.step_id,
            requires_operator=operator,
            reason_category=decision.outcome,
        )
    ]

